
# serveur_complet_propre.py
import os
import tornado.web
import tornado.websocket
import tornado.ioloop
import asyncio
import aiosqlite
import json
import signal
from datetime import datetime

DB_PATH = "surveillance.db"

# Dictionnaire pour stocker les préférences de chaque client
preferences_clients = {}

# Flag pour indiquer que le serveur est en train de s'arrêter
server_shutting_down = False

class CapteurWSHandler(tornado.websocket.WebSocketHandler):
    """
    WebSocket pour gérer clients et capteurs
    """
    clients = {}  # client_id -> websocket

    def check_origin(self, origin):
        return True

    def open(self):
        global server_shutting_down
        if server_shutting_down:
            self.close()
            return

        try:
            self.client_id = int(self.get_argument("client_id", 0))
            self.nom = self.get_argument("nom", f"Client{self.client_id}")
            CapteurWSHandler.clients[self.client_id] = self
            print(f" [WS] {self.nom} connecté (id={self.client_id})")
            print(f" Total clients connectés: {len(CapteurWSHandler.clients)}")
        except Exception as e:
            print(f" Erreur lors de l'ouverture: {e}")

    def on_close(self):
        try:
            if hasattr(self, "client_id"):
                CapteurWSHandler.clients.pop(self.client_id, None)
                preferences_clients.pop(self.client_id, None)
                print(f" [WS] {self.nom} déconnecté (id={self.client_id})")
                print(f" Total clients connectés: {len(CapteurWSHandler.clients)}")
        except Exception as e:
            print(f" Erreur lors de la fermeture: {e}")

    async def on_message(self, message):
        try:
            data = json.loads(message)
            print(f" Message reçu: {data.get('type')}")
        except json.JSONDecodeError:
            print(f" Message invalide: {message}")
            return

        msg_type = data.get("type")

        if msg_type == "preferences":
            # Enregistrer les préférences
            preferences_clients[self.client_id] = {"villes": data.get("villes", {})}
            await self.write_message(json.dumps({
                "type": "confirmation",
                "message": f"Préférences enregistrées pour {self.nom}"
            }))
            print(f" [WS] Préférences pour {self.nom} : {preferences_clients[self.client_id]}")

        elif msg_type == "mesure":
            # Vérifier d'abord les alertes
            await self.verifier_alertes(data)
            # Ensuite diffuser à tous les clients (sauf les capteurs)
            await self.diffuser_mesures(data)
            print(f"🌡️ [Mesure] {data['capteur']}: {data['valeur']}°C")

    async def diffuser_mesures(self, mesure):
        clients_envoyes = 0
        for client_id, ws in list(CapteurWSHandler.clients.items()):
            try:
                if client_id == 0:
                    continue
                if ws.ws_connection and not ws.ws_connection.is_closing():
                    mesure_with_type = mesure.copy()
                    if "type" not in mesure_with_type:
                        mesure_with_type["type"] = "mesure"
                    await ws.write_message(json.dumps(mesure_with_type))
                    clients_envoyes += 1
            except tornado.websocket.WebSocketClosedError:
                CapteurWSHandler.clients.pop(client_id, None)
            except Exception as e:
                print(f"⚠️ Erreur envoi au client {client_id}: {e}")
                CapteurWSHandler.clients.pop(client_id, None)
        if clients_envoyes > 0:
            print(f" Mesure envoyée à {clients_envoyes} client(s)")

    async def verifier_alertes(self, mesure):
        alertes_envoyees = 0
        for client_id, ws in list(CapteurWSHandler.clients.items()):
            try:
                if client_id == 0:
                    continue
                prefs = preferences_clients.get(client_id)
                if not prefs:
                    continue
                try:
                    ville = mesure["capteur"].split("_")[1]
                except:
                    continue
                if ville in prefs.get("villes", {}):
                    seuils = prefs["villes"][ville]
                    valeur = mesure["valeur"]
                    if valeur < seuils.get("seuil_min", float("-inf")) or valeur > seuils.get("seuil_max", float("inf")):
                        alerte = {
                            "type": "alerte",
                            "client_id": client_id,
                            "nom": ws.nom,
                            "capteur": mesure["capteur"],
                            "valeur": valeur,
                            "niveau": "warning",
                            "message": f"⚠️ Seuil dépassé sur {mesure['capteur']} ({valeur}°C)",
                            "heure": mesure["heure"]
                        }
                        await persist_alert(alerte)
                        if ws.ws_connection and not ws.ws_connection.is_closing():
                            await ws.write_message(json.dumps(alerte))
                            alertes_envoyees += 1
                            print(f"Alerte envoyée au client {client_id}")
            except Exception as e:
                print(f"Erreur vérification alerte pour client {client_id}: {e}")
        if alertes_envoyees > 0:
            print(f" {alertes_envoyees} alerte(s) envoyée(s)")

async def persist_alert(alerte):
    try:
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("""
                INSERT INTO alertes (client_id, nom, capteur, valeur, niveau, message, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (alerte["client_id"], alerte["nom"], alerte["capteur"], alerte["valeur"],
                  alerte["niveau"], alerte["message"], alerte["heure"]))
            await db.commit()
    except Exception as e:
        print(f" Erreur sauvegarde alerte: {e}")

class AlertesHandler(tornado.web.RequestHandler):
    async def get(self):
        try:
            client_id = int(self.get_argument("client_id", 0))
            limite = int(self.get_argument("limite", 50))
            async with aiosqlite.connect(DB_PATH) as db:
                db.row_factory = aiosqlite.Row
                async with db.execute("""
                    SELECT * FROM alertes WHERE client_id=? ORDER BY timestamp DESC LIMIT ?
                """, (client_id, limite)) as cursor:
                    rows = await cursor.fetchall()
            alertes = [dict(r) for r in rows]
            self.write({"alertes": alertes, "total": len(alertes)})
        except Exception as e:
            self.write({"error": str(e)})

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS alertes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                client_id INTEGER,
                nom TEXT,
                capteur TEXT,
                valeur REAL,
                niveau TEXT,
                message TEXT,
                timestamp TEXT
            )
        """)
        await db.commit()
    print(f"💾 [DB] Base initialisée : {DB_PATH}")

def make_app():
    return tornado.web.Application([
        (r"/ws", CapteurWSHandler),
        (r"/api/alertes", AlertesHandler),
        (r"/(.*)", tornado.web.StaticFileHandler, {
            "path": os.getcwd(),
            "default_filename": "index.html"
        }),
    ], debug=True, websocket_ping_interval=10, websocket_ping_timeout=30)

async def main():
    global server_shutting_down
    await init_db()
    app = make_app()
    app.listen(8888)
    print("=" * 50)
    print(" SERVEUR TORNADO DÉMARRÉ")
    print("=" * 50)
    print(" WebSocket : ws://localhost:8888/ws")
    print(" API REST : http://localhost:8888/api/alertes?client_id=1")
    print(" Mode: Diffusion à tous les clients")
    print("=" * 50)

    stop_event = asyncio.Event()

    # Gestion des signaux Ctrl+C
    def signal_handler(sig, frame):
        global server_shutting_down
        print("\n Arrêt du serveur demandé...")
        server_shutting_down = True
        stop_event.set()

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    await stop_event.wait()

    # Fermer tous les WebSocket
    print(" Fermeture des clients WebSocket...")
    for ws in list(CapteurWSHandler.clients.values()):
        try:
            await ws.close()
        except:
            pass
    print("✅ Serveur arrêté proprement")

if __name__ == "__main__":
    asyncio.run(main())
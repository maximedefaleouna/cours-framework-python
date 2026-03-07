import tornado.web
import tornado.ioloop
import asyncio
import json
from datetime import datetime
from collections import defaultdict
import uuid
import os


# ==============================
# Gestionnaire central des notifications
# ==============================
class GestionnaireNotifications:
    """Gestionnaire central des abonnés et des notifications."""

    def __init__(self):
        # {user_id: [NotificationsSSEHandler, ...]}
        self.abonnes = defaultdict(list)
        # File d'attente : notifications arrivées hors connexion
        self.en_attente = defaultdict(list)

    def abonner(self, user_id, handler):
        """Enregistrer un handler SSE et rejouer les notifications manquées."""
        self.abonnes[user_id].append(handler)
        for notif in self.en_attente[user_id]:
            handler._envoyer_sse("notification", notif)
        self.en_attente[user_id].clear()

    def desabonner(self, user_id, handler):
        if handler in self.abonnes[user_id]:
            self.abonnes[user_id].remove(handler)

    def notifier(self, user_id, notification):
        """Envoyer une notification à un utilisateur spécifique."""
        handlers = self.abonnes.get(user_id, [])
        if handlers:
            for h in handlers:
                try:
                    h._envoyer_sse("notification", notification)
                except Exception:
                    pass
        else:
            # Utilisateur hors ligne : stocker pour plus tard
            self.en_attente[user_id].append(notification)

    def notifier_tous(self, notification):
        """Diffuser une notification à tous les abonnés connectés."""
        for handlers in self.abonnes.values():
            for h in handlers:
                try:
                    h._envoyer_sse("notification", notification)
                except Exception:
                    pass


# Instance globale du gestionnaire
gestionnaire_notifs = GestionnaireNotifications()


# ==============================
# Handler SSE pour notifications par utilisateur
# ==============================
class NotificationsSSEHandler(tornado.web.RequestHandler):
    """
    Client SSE par utilisateur : GET /sse/notifs/<user_id>
    Connexion HTTP persistante ; le serveur pousse les événements.
    """

    async def get(self, user_id):
        # En-têtes obligatoires SSE
        self.set_header("Content-Type", "text/event-stream")
        self.set_header("Cache-Control", "no-cache")
        self.set_header("Connection", "keep-alive")
        self.set_header("Access-Control-Allow-Origin", "*")

        # Abonnement de l'utilisateur
        gestionnaire_notifs.abonner(user_id, self)

        # Evénement de confirmation de connexion
        self._envoyer_sse("connexion", {
            "user_id": user_id,
            "message": "Abonnement aux notifications actif"
        })

        try:
            while True:
                # Heartbeat toutes les 15s pour garder la connexion vivante
                await asyncio.sleep(15)
                self._envoyer_sse("ping", {
                    "heure": datetime.now().isoformat()
                })
        except asyncio.CancelledError:
            pass  # Client déconnecté brutalement
        finally:
            gestionnaire_notifs.desabonner(user_id, self)

    def _envoyer_sse(self, event, data):
        """Formater et envoyer un événement SSE."""
        try:
            self.write(f"event: {event}\n")
            self.write(f"data: {json.dumps(data)}\n\n")
            self.flush()
        except Exception:
            pass  # Connexion déjà fermée


# ==============================
# Handler REST pour envoyer des notifications
# ==============================
class EnvoyerNotifHandler(tornado.web.RequestHandler):
    """
    API REST : POST /api/notifier
    Payload JSON : {user_id?, titre, message, niveau}
    niveau : "info" | "succes" | "warning" | "erreur"
    """

    async def post(self):
        try:
            data = json.loads(self.request.body)
        except json.JSONDecodeError:
            self.set_status(400)
            self.write({"erreur": "JSON invalide"})
            return

        notif = {
            "id": str(uuid.uuid4()),
            "titre": data.get("titre", "Notification"),
            "message": data.get("message", ""),
            "niveau": data.get("niveau", "info"),  # info | succes | warning | erreur
            "heure": datetime.now().isoformat()
        }

        user_id = data.get("user_id")
        if user_id:
            gestionnaire_notifs.notifier(str(user_id), notif)
            self.write({"message": f"Notification envoyee a {user_id}"})
        else:
            gestionnaire_notifs.notifier_tous(notif)
            self.write({"message": "Notification diffusee a tous"})


# ==============================
# Handler SSE pour le tableau de bord
# ==============================
class TableauBordHandler(tornado.web.RequestHandler):
    """
    Tableau de bord SSE : GET /sse/dashboard
    Envoie des métriques toutes les 3 secondes.
    """

    abonnes = set()  # Tous les clients dashboard connectés

    async def get(self):
        self.set_header("Content-Type", "text/event-stream")
        self.set_header("Cache-Control", "no-cache")
        self.set_header("Access-Control-Allow-Origin", "*")

        TableauBordHandler.abonnes.add(self)
        self._envoyer_sse("connexion", {"message": "Dashboard connecte"})

        try:
            while True:
                metriques = await self._collecter_metriques()
                self._envoyer_sse("metriques", metriques)
                await asyncio.sleep(3)
        except asyncio.CancelledError:
            pass
        finally:
            TableauBordHandler.abonnes.discard(self)

    async def _collecter_metriques(self):
        """Collecter les métriques (simulation ; remplacer par psutil en prod)."""
        import random
        return {
            "cpu": round(random.uniform(10, 90), 1),
            "memoire": round(random.uniform(40, 80), 1),
            "connexions": len(gestionnaire_notifs.abonnes),
            "requetes": random.randint(100, 500),
            "heure": datetime.now().isoformat()
        }

    def _envoyer_sse(self, event, data):
        try:
            self.write(f"event: {event}\n")
            self.write(f"data: {json.dumps(data)}\n\n")
            self.flush()
        except Exception:
            TableauBordHandler.abonnes.discard(self)


# ==============================
# Création de l'application Tornado
# ==============================
def make_app():
    return tornado.web.Application([
        (r"/sse/notifs/(.+)", NotificationsSSEHandler),
        (r"/sse/dashboard", TableauBordHandler),
        (r"/api/notifier", EnvoyerNotifHandler),
        # (r"/", tornado.web.StaticFileHandler, {"path": ".", "default_filename": "dashboard.html"}),
         (r"/(.*)", tornado.web.StaticFileHandler, {
            "path": os.path.join(os.path.dirname(__file__)),  # dossier courant
            "default_filename": "dashboard.html"
        }),
    ], debug=True)


# ==============================
# Point d'entrée
# ==============================
if __name__ == "__main__":
    app = make_app()
    app.listen(9000)
    print("Serveur Tornado demarre sur http://localhost:9000")
    print(" SSE notifications : http://localhost:9000/sse/notifs/<user_id>")
    print(" SSE dashboard : http://localhost:9000/sse/dashboard")
    print(" API notifier : POST http://localhost:9000/api/notifier")
    tornado.ioloop.IOLoop.current().start()


# capteur_client.py (version robuste)
import asyncio
import websockets
import json
import random
from datetime import datetime

villes_togo = ["Lomé", "Sokodé", "Kara", "Kpalimé", "Aného", "Atakpamé", "Bafilo", "Dapaong"]

async def envoyer_mesures():
    while True:  # Boucle de reconnexion
        try:
            uri = "ws://localhost:8888/ws?client_id=0&nom=Capteur1"
            print(f"🔄 Tentative de connexion du capteur...")
            
            async with websockets.connect(uri, ping_interval=20, ping_timeout=60) as websocket:
                print("✅ [CapteurClient] Connecté au serveur Tornado")
                
                while True:
                    for ville in villes_togo:
                        mesure = {
                            "type": "mesure",
                            "capteur": f"Temp_{ville}",
                            "valeur": round(random.uniform(25, 40), 1),
                            "unite": "C",
                            "heure": datetime.now().isoformat(),
                            "ville": ville
                        }
                        try:
                            await websocket.send(json.dumps(mesure))
                            print(f" [Capteur] {ville}: {mesure['valeur']}°C")
                        except:
                            print(f" Erreur envoi pour {ville}")
                            break
                    
                    await asyncio.sleep(2)
                    
        except websockets.ConnectionClosed:
            print(" [CapteurClient] Connexion perdue, reconnexion dans 3s...")
            await asyncio.sleep(3)
        except Exception as e:
            print(f" [CapteurClient] Erreur: {e}")
            await asyncio.sleep(3)

if __name__ == "__main__":
    print(" Démarrage du capteur...")
    asyncio.run(envoyer_mesures())
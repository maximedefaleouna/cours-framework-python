
import tornado.websocket
import tornado.web
import tornado.ioloop
import json
from datetime import datetime
from collections import defaultdict


class GestionnaireSalles:

    def __init__(self):
        self.salles = defaultdict(dict)
        self.historique = defaultdict(list)

    def rejoindre(self, salle, ws, pseudo):
        self.salles[salle][ws] = {
            "pseudo": pseudo,
            "connexion": datetime.now().isoformat()
        }

    def quitter(self, ws):

        for salle in list(self.salles.keys()):
            if ws in self.salles[salle]:
                pseudo = self.salles[salle].pop(ws)["pseudo"]

                if not self.salles[salle]:
                    del self.salles[salle]

                return salle, pseudo

        return None, None

    def diffuser_salle(self, salle, message, exclu=None):

        msg_json = json.dumps(message)
        a_supprimer = set()

        for ws in self.salles.get(salle, {}):

            if ws is exclu:
                continue

            try:
                ws.write_message(msg_json)
            except:
                a_supprimer.add(ws)

        for ws in a_supprimer:
            self.salles[salle].pop(ws, None)

    def ajouter_historique(self, salle, message):

        self.historique[salle].append(message)

        if len(self.historique[salle]) > 50:
            self.historique[salle].pop(0)

    def members(self, salle):
        return [info["pseudo"] for info in self.salles.get(salle, {}).values()]

    def list_salles(self):
        return {s: len(m) for s, m in self.salles.items() if m}


gestionnaire = GestionnaireSalles()


class ChatSalleHandler(tornado.websocket.WebSocketHandler):

    def check_origin(self, origin):
        return True

    def open(self):

        self.pseudo = None
        self.salle = None

        self.write_message(json.dumps({
            "type": "connexion",
            "message": "Bienvenue. Envoyez votre pseudo et votre salle."
        }))

    def on_message(self, message):

        try:
            data = json.loads(message)

        except json.JSONDecodeError:
            self.write_message(json.dumps({
                "type": "error",
                "message": "JSON invalide"
            }))
            return

        type_msg = data.get("type")

        if type_msg == "rejoindre":
            self._rejoindre_salle(data)

        elif type_msg == "message":
            self._envoyer_message(data)

        elif type_msg == "liste_salles":
            self._lister_salles()

        elif type_msg == "historique":
            self._envoyer_historique()

    def _rejoindre_salle(self, data):

        pseudo = data.get("pseudo", "").strip()
        salle = data.get("salle", "").strip()

        if not pseudo:
            self.write_message(json.dumps({
                "type": "erreur",
                "message": "Veuillez renseigner votre pseudo"
            }))
            return

        if not salle:
            self.write_message(json.dumps({
                "type": "erreur",
                "message": "Veuillez renseigner votre salle"
            }))
            return

        gestionnaire.rejoindre(salle, self, pseudo)

        self.pseudo = pseudo
        self.salle = salle

        self.write_message(json.dumps({
            "type": "rejoindre",
            "message": "Vous avez rejoint la salle",
            "salle": salle,
            "pseudo": pseudo,
            "members": gestionnaire.members(salle),
            "historique": gestionnaire.historique[salle][-20:]
        }))

        gestionnaire.diffuser_salle(salle, {
            "type": "systeme",
            "message": f"{pseudo} a rejoint la salle",
            "members": gestionnaire.members(salle),
            "heure": datetime.now().strftime("%H:%M:%S")
        }, exclu=self)

    def _envoyer_message(self, data):

        if not self.pseudo or not self.salle:
            self.write_message(json.dumps({
                "type": "erreur",
                "message": "Vous devez rejoindre une salle avant d'envoyer un message"
            }))
            return

        texte = data.get("texte", "").strip()

        if not texte:
            return

        msg = {
            "type": "message",
            "pseudo": self.pseudo,
            "message": texte,
            "heure": datetime.now().strftime("%H:%M:%S")
        }

        gestionnaire.ajouter_historique(self.salle, msg)

        gestionnaire.diffuser_salle(self.salle, msg)

    def _lister_salles(self):

        self.write_message(json.dumps({
            "type": "salles",
            "salles": gestionnaire.list_salles()
        }))

    def _envoyer_historique(self):

        self.write_message(json.dumps({
            "type": "historique",
            "historique": gestionnaire.historique.get(self.salle, [])
        }))

    def on_close(self):

        if self.pseudo and self.salle:

            salle, pseudo = gestionnaire.quitter(self)

            if salle:

                gestionnaire.diffuser_salle(salle, {
                    "type": "systeme",
                    "message": f"{pseudo} a quitté la salle",
                    "members": gestionnaire.members(salle),
                    "heure": datetime.now().strftime("%H:%M:%S")
                })


class SallesAPIHandler(tornado.web.RequestHandler):

    def get(self):
        self.write(json.dumps(gestionnaire.list_salles()))


def make_app():

    return tornado.web.Application([

        (r"/ws/chat", ChatSalleHandler),

        (r"/api/salles", SallesAPIHandler),

        (r"/(.*)", tornado.web.StaticFileHandler, {
            "path": ".",
            "default_filename": "index.html"
        }),

    ], debug=True)


if __name__ == "__main__":

    app = make_app()

    app.listen(8888)

    print("Serveur démarré sur le port 8888")
    print("WebSocket disponible sur ws://localhost:8888/ws/chat")

    tornado.ioloop.IOLoop.current().start()
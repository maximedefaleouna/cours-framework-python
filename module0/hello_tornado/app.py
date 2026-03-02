import tornado.ioloop
import tornado.web



class AcceuiHandler(tornado.web.RequestHandler):
    def get(self):
        self.write("<h1> Bonjour depuis Tornado </h1>")
        self.write("<p>Framework asynchrone Python")


class SaluerHandler(tornado.web.RequestHandler):
    def get(self, nom):
        self.set_header("Content-Type", "text/html; charset=utf-8")
        self.write(f"<h2> Bonjour {nom} </h2>")


def make_app():
    return tornado.web.Application([
        (r"/", AcceuiHandler),
        (r"/saluer/([a-zA-Z]+)", SaluerHandler),
    ])
if __name__ == "__main__":
    app = make_app()
    app.listen(8888)
    print("Serveur en cours de fonctionnement sur http://localhost:8888")
    tornado.ioloop.IOLoop.current().start()

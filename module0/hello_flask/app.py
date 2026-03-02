from flask import Flask


app = Flask(__name__)
print(app)


@app.route("/")
def acceuil():
    return "<h1>Bonjour depuis Flask !"


@app.route("/saluer/<nom>")
def saluer(nom):
    return f"<h2>Bonjour {nom} ! Bienvenu a l'université de kara</h2>"


@app.route('/a-propos')
def a_propos():
    return "<h1>A propos</h1><p>Ceci est une application Flask</p>"



if __name__ == '__main__':
    app.run(debug=True , port = 5000)

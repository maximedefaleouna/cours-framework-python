from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from marshmallow import Schema, fields, validates, ValidationError
from datetime import datetime

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///etudiants.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)



class Etudiant(db.Model):
    __tablename__ = 'etudiants'

    id = db.Column(db.Integer, primary_key=True)
    matricule = db.Column(db.String(20), unique=True, nullable=False)
    nom = db.Column(db.String(20), nullable=False)
    prenom = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(100), nullable=False)
    filiere = db.Column(db.String(100), nullable=False)
    annee = db.Column(db.Integer, nullable=False)
    date_inscription = db.Column(db.DateTime, default=datetime.utcnow)

    notes = db.relationship(
        'Note',
        backref='etudiant',
        cascade='all, delete-orphan',
        lazy="dynamic"
    )

    @property
    def moyenne(self):
        all_notes = self.notes.all()
        if not all_notes:
            return None
        total = sum(n.valeur * n.coefficient for n in all_notes)
        coeff = sum(n.coefficient for n in all_notes)
        return round(total / coeff, 2) if coeff else None

    def to_dict(self, with_notes=False):
        data = {
            'id': self.id,
            'matricule': self.matricule,
            'nom': self.nom,
            'prenom': self.prenom,
            'email': self.email,
            'filiere': self.filiere,
            'annee': self.annee,
            'date_inscription': self.date_inscription.isoformat(),
            
        }

        if with_notes:
            data['notes'] = [n.to_dict() for n in self.notes.all()]

        return data


class Note(db.Model):
    __tablename__ = 'notes'

    id = db.Column(db.Integer, primary_key=True)
    matiere = db.Column(db.String(100), nullable=False)
    valeur = db.Column(db.Float, nullable=False)
    coefficient = db.Column(db.Float, default=1.0)
    date_examen = db.Column(db.Date, nullable=False)

    etudiant_id = db.Column(
        db.Integer,
        db.ForeignKey('etudiants.id'),
        nullable=False
    )

    def to_dict(self):
        return {
            'id': self.id,
            'matiere': self.matiere,
            'valeur': self.valeur,
            'coefficient': self.coefficient,
            'date_examen': self.date_examen.isoformat()
        }



class EtudiantSchema(Schema):
    id = fields.Int(dump_only=True)
    matricule = fields.Str(required=True)
    nom = fields.Str(required=True)
    prenom = fields.Str(required=True)
    email = fields.Email(required=True)
    filiere = fields.Str(required=True)
    annee = fields.Int(required=True)

    @validates("annee")
    def validate_annee(self, value , **kwargs):
        if not 1 <= value <= 5:
            raise ValidationError("L'année doit être comprise entre 1 et 5")


class NoteSchema(Schema):
    id = fields.Int(dump_only=True)
    matiere = fields.Str(required=True)
    valeur = fields.Float(required=True)
    coefficient = fields.Float(load_default=1.0)
    date_examen = fields.Date(required=True)

    @validates("valeur")
    def validate_valeur(self, value, **kwargs):
        if not 0 <= value <= 20:
            raise ValidationError("La note doit être comprise entre 0 et 20")


etudiant_schema = EtudiantSchema()
etudiants_schema = EtudiantSchema(many=True)
note_schema = NoteSchema()



def erreur(msg, code, details=None):
    data = {"error": msg, "code": code}
    if details:
        data["details"] = details
    return jsonify(data), code


@app.errorhandler(404)
def not_found(e):
    return erreur("Ressource introuvable", 404)


@app.errorhandler(500)
def server_error(e):
    db.session.rollback()
    return erreur("Erreur interne du serveur", 500)




@app.route('/api/etudiants', methods=['GET'])
def lister_etudiants():
    filiere = request.args.get('filiere')
    annee = request.args.get('annee', type=int)
    recherche = request.args.get('q')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)

    q = Etudiant.query

    if filiere:
        q = q.filter(Etudiant.filiere.ilike(f'%{filiere}%'))

    if annee:
        q = q.filter_by(annee=annee)

    if recherche:
        t = f'%{recherche}%'
        q = q.filter(
            db.or_(
                Etudiant.nom.ilike(t),
                Etudiant.prenom.ilike(t),
                Etudiant.matricule.ilike(t)
            )
        )

    pag = q.order_by(Etudiant.nom).paginate(
        page=page,
        per_page=per_page,
        error_out=False
    )

    return jsonify({
        'etudiants': [e.to_dict() for e in pag.items],
        'total': pag.total,
        'pages': pag.pages,
        'page': page
    }), 200


@app.route('/api/etudiants/<int:eid>', methods=['GET'])
def get_etudiant(eid):
    return jsonify(
        Etudiant.query.get_or_404(eid).to_dict(with_notes=True)
    ), 200


@app.route('/api/etudiants', methods=['POST'])
def creer_etudiant():
    data = request.get_json()

    if not data:
        return erreur("Corps JSON requis", 400)

    try:
        valide = etudiant_schema.load(data)
    except ValidationError as e:
        print(e.messages)
        return erreur("Donnees invalides", 422, e.messages)

    if Etudiant.query.filter_by(matricule=valide['matricule']).first():
        return erreur("Matricule deja utilise", 409)

    etudiant = Etudiant(**valide)
    db.session.add(etudiant)
    db.session.commit()

    return jsonify(etudiant.to_dict()), 201


@app.route('/api/etudiants/<int:eid>', methods=['PUT'])
def modifier_etudiant(eid):
    etudiant = Etudiant.query.get_or_404(eid)
    data = request.get_json()

    try:
        valide = etudiant_schema.load(data, partial=True)
    except ValidationError as e:
        return erreur("Donnees invalides", 422, e.messages)

    for cle, val in valide.items():
        setattr(etudiant, cle, val)

    db.session.commit()
    return jsonify(etudiant.to_dict()), 200


@app.route('/api/etudiants/<int:eid>', methods=['DELETE'])
def supprimer_etudiant(eid):
    etudiant = Etudiant.query.get_or_404(eid)
    nom = f"{etudiant.prenom} {etudiant.nom}"

    db.session.delete(etudiant)
    db.session.commit()

    return jsonify({'message': f'{nom} supprime.'}), 200



@app.route('/api/etudiants/<int:eid>/notes', methods=['GET'])
def get_notes(eid):
    e = Etudiant.query.get_or_404(eid)

    return jsonify({
        'etudiant': f'{e.prenom} {e.nom}',
        'notes': [n.to_dict() for n in e.notes.all()],
        'moyenne': e.moyenne
    }), 200


@app.route('/api/etudiants/<int:eid>/notes', methods=['POST'])
def ajouter_note(eid):
    e = Etudiant.query.get_or_404(eid)

    try:
        valide = note_schema.load(request.get_json())
    except ValidationError as err:
        return erreur("Donnees invalides", 422, err.messages)

    note = Note(**valide, etudiant_id=eid)
    db.session.add(note)
    db.session.commit()

    return jsonify({
        'note': note.to_dict(),
        'nouvelle_moyenne': e.moyenne
    }), 201




with app.app_context():
    db.create_all()  
if __name__ == '__main__':
    app.run(debug=True)
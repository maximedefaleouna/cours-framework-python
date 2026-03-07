from datetime import datetime , date
from extension import db



class Auteur(db.Model):
    __tablename__ = 'auteur'
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(50), nullable=False)
    prenom = db.Column(db.String(50), nullable=False)
    biographie = db.Column(db.Text, nullable=False)
    nationalite = db.Column(db.String(50), nullable=False)
    livres = db.relationship('Livre', backref='auteur', lazy="dynamic")

    def to_dict(self , with_livres=False):
        data = {
            'id': self.id,
            'nom': self.nom,
            'prenom': self.prenom,
            'biographie': self.biographie,
            'nationalite': self.nationalite
        }
        if with_livres:
            data['livres'] = [livre.to_dict() for livre in self.livres]
        return data


class Livre(db.Model):
    __tablename__ = 'livre'
    id = db.Column(db.Integer, primary_key=True)
    titre = db.Column(db.String(50), nullable=False)
    isbn = db.Column(db.String(50), nullable=False)
    annee = db.Column(db.Integer, nullable=False)
    genre = db.Column(db.String(50), nullable=False)
    nb_exemplaires = db.Column(db.Integer, nullable=False)
    description = db.Column(db.Text, nullable=False)
    auteur_id = db.Column(db.Integer, db.ForeignKey('auteur.id'), nullable=False)
    emprunts = db.relationship('Emprunt', backref='livre', lazy="dynamic")


    @property
    def dispo(self):
        return self.nb_exemplaires - self.emprunts.filter_by(rendu = False).count()
    

    @property
    def est_dispo(self):
        return self.dispo > 0
    
    def to_dict(self):
        return {
            'id': self.id,
            'titre': self.titre,
            'isbn': self.isbn,
            'annee': self.annee,
            'genre': self.genre,
            'nb_exemplaires': self.nb_exemplaires,
            'description': self.description,
            'auteur': self.auteur.to_dict(),
            'disponibles': self.dispo,
            'disponible': self.est_dispo
        }

class Emprunteur(db.Model):
    __tablename__ = 'emprunteurs'
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(50), nullable=False)
    prenom = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(50), nullable=False)
    telephone = db.Column(db.String(50), nullable=False)
    emprunts = db.relationship('Emprunt', backref='emprunteur', lazy="dynamic")

    @property
    def actifs(self):
        return self.emprunts.filter_by(rendu = False).count()
    
    def to_dict(self):
        return {
            'id': self.id,
            'nom': self.nom,
            'prenom': self.prenom,
            'email': self.email,
            'telephone': self.telephone,
            'emprunts': [emprunt.to_dict() for emprunt in self.emprunts]
        }
    

class Emprunt(db.Model):
    __tablename__ = "emprunts"
    id = db.Column(db.Integer, primary_key=True)
    emprunteur_id = db.Column(db.Integer, db.ForeignKey('emprunteurs.id'), nullable=False)
    livre_id = db.Column(db.Integer, db.ForeignKey('livre.id'), nullable=False)
    date_emprunt = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    date_retour_prevue = db.Column(db.DateTime, nullable=True)
    date_retour_effectif = db.Column(db.DateTime, nullable=True)
    rendu = db.Column(db.Boolean, nullable=False, default=False)


    @property
    def est_en_retard(self):
        return not self.rendu and self.date_retour_prevue < datetime.utcnow()
    
    def to_dict(self):
        return {
            'id': self.id,
            'emprunteur': self.emprunteur.to_dict(),
            'livre': self.livre.to_dict(),
            'date_emprunt': self.date_emprunt.isoformat(),
            'date_retour_prevue': self.date_retour_prevue.isoformat() if self.date_retour_prevue else None,
            'date_retour_effective': self.date_retour_effectif.isoformat() if self.date_retour_effectif else None,
            'rendu': self.rendu,
            'en_retard':self.est_en_retard
        }
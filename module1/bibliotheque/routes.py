from flask import Blueprint , request , jsonify
from datetime import date , timedelta
from models import db , Livre , Emprunt , Emprunteur , Auteur



bp = Blueprint('biblio', __name__ , url_prefix='/api')


@bp.route('/livres', methods=['GET'])
def lister_livres():
    genre = request.args.get('genre')
    q = request.args.get('q')
    dispo_str = request.args.get('disponible')
    query = Livre.query.join(Auteur)

    if genre:
        query = query.filter(Livre.genre.ilike(f'%{genre}%'))

    if q:
        query = query.filter(Livre.titre.ilike(f'%{q}%'), Auteur.nom.ilike(f'%{q}%'), Auteur.prenom.ilike(f'%{q}%'))

    
    livres = query.all()
    if dispo_str == 'true':
        livres = [livre for livre in livres if livre.est_dispo]

    
    return jsonify({'livres':[l.to_dict() for l in livres],'total':len(livres)}) , 200
   
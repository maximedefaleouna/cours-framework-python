
import pytest
from api_etudiants import app, db, Etudiant


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


@pytest.fixture
def init_db():
    with app.app_context():
        db.create_all()
        yield db
        db.session.remove()
        db.drop_all()



class TestEtudiants:

    def test_liste_vide(self, client, init_db):
        """Au départ, la liste des étudiants est vide."""
        rep = client.get('/api/etudiants')
        assert rep.status_code == 200
        assert rep.get_json()['total'] == 0

    def test_creer_etudiant_valide(self, client, init_db):
        """Créer un étudiant retourne 201 avec les données créées."""
        payload = {
            'matricule': 'ETU001',
            'nom': 'Koffi',
            'prenom': 'Jean',
            'email': 'jean@kara.tg',
            'filiere': 'Maths',
            'annee': 2
        }
        rep = client.post('/api/etudiants', json=payload)
        assert rep.status_code == 201
        data = rep.get_json()
        assert data['matricule'] == 'ETU001'
        assert 'id' in data

    def test_creer_etudiant_annee_invalide(self, client, init_db):
        """Année invalide -> 422."""
        payload = {
            'matricule': 'ETU002',
            'nom': 'A',
            'prenom': 'B',
            'email': 'b@kara.tg',
            'filiere': 'Info',
            'annee': 6
        }
        rep = client.post('/api/etudiants', json=payload)
        assert rep.status_code == 422

    def test_etudiant_inexistant(self, client, init_db):
        """Récupérer un étudiant avec un id inconnu -> 404."""
        rep = client.get('/api/etudiants/9999')
        assert rep.status_code == 404

    def test_modifier_etudiant(self, client, init_db):
        """Créer puis modifier un étudiant."""
        # Créer
        payload = {
            'matricule': 'ETU003',
            'nom': 'A',
            'prenom': 'B',
            'email': 'ab@kara.tg',
            'filiere': 'Physique',
            'annee': 1
        }
        rep = client.post('/api/etudiants', json=payload)
        eid = rep.get_json()['id']

        # Modifier
        maj = {'nom': 'Updated'}
        rep2 = client.put(f'/api/etudiants/{eid}', json=maj)
        assert rep2.status_code == 200
        assert rep2.get_json()['nom'] == 'Updated'

    def test_supprimer_etudiant(self, client, init_db):
        """Créer puis supprimer un étudiant."""
        payload = {
            'matricule': 'ETU004',
            'nom': 'X',
            'prenom': 'Y',
            'email': 'xy@kara.tg',
            'filiere': 'Chimie',
            'annee': 3
        }
        rep = client.post('/api/etudiants', json=payload)
        eid = rep.get_json()['id']

        # Supprimer
        rep2 = client.delete(f'/api/etudiants/{eid}')
        assert rep2.status_code == 200

        # Vérifier suppression
        rep3 = client.get(f'/api/etudiants/{eid}')
        assert rep3.status_code == 404



class TestNotes:

    def test_ajouter_note_et_calcul_moyenne(self, client, init_db):
        """Ajouter une note et vérifier la moyenne."""
        payload = {
            'matricule': 'ETU005',
            'nom': 'M',
            'prenom': 'N',
            'email': 'mn@kara.tg',
            'filiere': 'Maths',
            'annee': 2
        }
        rep = client.post('/api/etudiants', json=payload)
        eid = rep.get_json()['id']

        note_payload = {
            'matiere': 'Algebre',
            'valeur': 15,
            'coefficient': 2,
            'date_examen': '2026-03-07'
        }
        rep2 = client.post(f'/api/etudiants/{eid}/notes', json=note_payload)
        assert rep2.status_code == 201
        data = rep2.get_json()
        assert data['note']['matiere'] == 'Algebre'
        assert data['nouvelle_moyenne'] == 15.0

        # Ajouter 2ème note
        note_payload2 = {
            'matiere': 'Analyse',
            'valeur': 5,
            'coefficient': 1,
            'date_examen': '2026-03-07'
        }
        rep3 = client.post(f'/api/etudiants/{eid}/notes', json=note_payload2)
        assert rep3.status_code == 201
        data2 = rep3.get_json()
        # Moyenne pondérée = (15*2 + 5*1)/3 = 35/3 ≈ 11.67
        assert data2['nouvelle_moyenne'] == pytest.approx(11.67, 0.01)

    def test_get_notes_etudiant(self, client, init_db):
        """Récupérer les notes d'un étudiant."""
        # Créer étudiant
        payload = {
            'matricule': 'ETU006',
            'nom': 'P',
            'prenom': 'Q',
            'email': 'pq@kara.tg',
            'filiere': 'Physique',
            'annee': 1
        }
        rep = client.post('/api/etudiants', json=payload)
        eid = rep.get_json()['id']

        # Ajouter note
        note_payload = {
            'matiere': 'Physique',
            'valeur': 12,
            'coefficient': 1,
            'date_examen': '2026-03-07'
        }
        client.post(f'/api/etudiants/{eid}/notes', json=note_payload)

        # Vérifier récupération
        rep2 = client.get(f'/api/etudiants/{eid}/notes')
        data = rep2.get_json()
        assert rep2.status_code == 200
        assert len(data['notes']) == 1
        assert data['moyenne'] == 12


# test/conftest.py
import pytest
from api_etudiants import app as create_app
from api_etudiants import db as _db

@pytest.fixture(scope='session')
def app():
    """
    Crée l'application Flask en mode 'testing' avec une base en mémoire.
    """
    # Config test
    create_app.config = {
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
        'SQLALCHEMY_TRACK_MODIFICATIONS': False
    }
    with create_app.app_context():
        _db.create_all()  # Crée toutes les tables
        yield create_app
        _db.drop_all()    # Nettoyage à la fin de la session


@pytest.fixture(scope='function')
def db(app):
    """
    Fournit une base propre pour chaque test.
    """
    with app.app_context():
        yield _db
        _db.session.rollback()
        # Supprime toutes les lignes de toutes les tables
        for table in reversed(_db.metadata.sorted_tables):
            _db.session.execute(table.delete())
        _db.session.commit()


@pytest.fixture
def client(app):
    """
    Client Flask pour faire des requêtes HTTP simulées.
    """
    return app.test_client()
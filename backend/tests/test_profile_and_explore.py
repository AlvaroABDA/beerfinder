import unittest
from app import create_app
from app.bootstrap import bootstrap_database
from app.models import Beer, Fabricante, User, UserBeerPreference, db

from werkzeug.security import generate_password_hash

class ProfileAndExploreTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app({
            'TESTING': True,
            'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
            'WTF_CSRF_ENABLED': False,
            'SECRET_KEY': 'test-secret',
            'DISABLE_EXTERNAL_GEOCODING': True,
        })
        with self.app.app_context():
            bootstrap_database(self.app)
            # Crear usuario regular
            u = User(username='cervecero1', email='cervecero1@example.com', password=generate_password_hash('pass123'), email_verified=True)
            db.session.add(u)
            db.session.flush()
            self.user_id = u.id

            fab = Fabricante(name='Kukai Brewery', country='España', active=True)
            db.session.add(fab)
            db.session.flush()

            beer = Beer(name='Kukai IPA Special', brewery='Kukai Brewery', fabricante_id=fab.id, style='IPA', active=True)
            db.session.add(beer)
            db.session.flush()

            # Añadir preferencia
            pref = UserBeerPreference(user_id=u.id, beer_id=beer.id, preference='LIKE', notify_nearby=True)
            db.session.add(pref)
            db.session.commit()

        self.client = self.app.test_client()

    def test_explore_index_page(self):
        res = self.client.get('/')
        self.assertEqual(res.status_code, 200)
        html = res.data.decode('utf-8')
        # Buscador y filtros unificados
        self.assertIn('id="live-search-input"', html)
        self.assertIn('explore-chip', html)
        self.assertIn('RECOMENDADAS PARA TI', html)

    def test_profile_gamification_and_passport(self):
        # Iniciar sesión
        with self.client.session_transaction() as sess:
            sess['user_id'] = self.user_id
            sess['user_role'] = 'USER'

        res = self.client.get('/profile')
        self.assertEqual(res.status_code, 200)
        html = res.data.decode('utf-8')

        # Cabecera gamificada
        self.assertIn('profile-hero-card', html)
        self.assertIn('Nivel', html)
        self.assertIn('Puntos Cerveceros', html)
        self.assertIn('profile-xp-track', html)

        # Pestañas limpias
        self.assertIn('Pasaporte', html)
        self.assertIn('Mis Negocios', html)
        self.assertIn('Paladar &amp; Ajustes', html)

        # Pasaporte con cerveza favorita
        self.assertIn('Kukai IPA Special', html)
        self.assertIn('passport-item-row', html)

    def test_beers_list_page(self):
        res = self.client.get('/beers')
        self.assertEqual(res.status_code, 200)
        html = res.data.decode('utf-8')
        self.assertIn('id="searchInput"', html)
        self.assertIn('explore-chip', html)
        self.assertIn('id="resultsContainer"', html)

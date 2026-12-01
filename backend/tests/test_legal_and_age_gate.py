import unittest
from werkzeug.security import generate_password_hash

from app import create_app
from app.bootstrap import bootstrap_database
from app.models import User, db


class LegalAndAgeGateTestCase(unittest.TestCase):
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
        self.client = self.app.test_client()

    def test_legal_pages_render_without_age_gate_block(self):
        for path in ('/privacy', '/terms', '/account-deletion', '/delete-account-request'):
            res = self.client.get(path)
            self.assertEqual(res.status_code, 200, f"Fallo en {path}")
            html = res.data.decode('utf-8')
            self.assertNotIn('id="ageGateOverlay"', html)

    def test_age_gate_present_on_home_when_anonymous(self):
        res = self.client.get('/')
        self.assertEqual(res.status_code, 200)
        html = res.data.decode('utf-8')
        self.assertIn('id="ageGateOverlay"', html)
        self.assertIn('Soy mayor de 18 años', html)

    def test_register_requires_confirm_adult(self):
        with self.client.session_transaction() as sess:
            sess['csrf_token'] = 'test-csrf'
        res = self.client.post('/register', data={
            'csrf_token': 'test-csrf',
            'username': 'novato18',
            'email': 'novato18@example.com',
            'password': 'password123',
        })
        self.assertEqual(res.status_code, 400)
        with self.app.app_context():
            self.assertIsNone(User.query.filter_by(username='novato18').first())

    def test_register_succeeds_with_confirm_adult(self):
        with self.client.session_transaction() as sess:
            sess['csrf_token'] = 'test-csrf'
        res = self.client.post('/register', data={
            'csrf_token': 'test-csrf',
            'username': 'adulto18',
            'email': 'adulto18@example.com',
            'password': 'password123',
            'confirm_adult': '1',
        }, follow_redirects=False)
        self.assertEqual(res.status_code, 302)
        with self.app.app_context():
            u = User.query.filter_by(username='adulto18').first()
            self.assertIsNotNone(u)

    def test_delete_own_account(self):
        with self.app.app_context():
            u = User(
                username='borrarme',
                email='borrarme@example.com',
                password=generate_password_hash('pass1234'),
                email_verified=True,
            )
            db.session.add(u)
            db.session.commit()
            uid = u.id

        with self.client.session_transaction() as sess:
            sess['user_id'] = uid
            sess['user_role'] = 'USER'
            sess['csrf_token'] = 'test-csrf'

        res = self.client.post('/profile/delete-account', data={
            'csrf_token': 'test-csrf',
            'password': 'pass1234',
        }, follow_redirects=False)
        self.assertEqual(res.status_code, 302)

        with self.app.app_context():
            self.assertIsNone(db.session.get(User, uid))

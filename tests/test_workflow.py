"""Isolated PostgreSQL workflow tests; model calls are not treated as live evidence."""
import concurrent.futures
import json
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
import unittest

from fastapi.testclient import TestClient
from psycopg.types.json import Jsonb
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app


class Workflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not os.environ.get('PGDATABASE', '').endswith('_test'):
            raise RuntimeError('Tests require a separate database ending in _test.')
        app.initialize()
        os.environ['EDITOR_ACCOUNTS_JSON'] = json.dumps({
            name: app.password_hash('test-password') for name in ['writer', 'reviewer', 'other']})

    def setUp(self):
        with app.connect() as db:
            db.execute('TRUNCATE events,guides,sources,sessions,quota,login_attempts RESTART IDENTITY CASCADE')
            db.execute('''INSERT INTO sources(id,title,url,section,text,hash,accessed,permission,embedding)
                VALUES ('source','Test source','https://example.test/source','Test section',
                'Test fixture says review is required.','hash-1','2026-12-07','Synthetic test fixture',%s::vector)''',
                (str([0.0] * 768),))
            source = app.source_snapshot(db.execute('SELECT * FROM sources').fetchone())
            db.execute('''INSERT INTO guides(id,title,summary,claims,sources,state,created_by,last_editor)
                VALUES ('fixture','Fixture guide','Synthetic test guide',%s,%s,'draft','writer','writer')''',
                (Jsonb([{'text': 'Review required.', 'source_id': 'source'}]), Jsonb([source])))
        self.client = TestClient(app.app, base_url='https://portfolio.bombayv.com')

    def client_as(self, user):
        client = TestClient(app.app, base_url='https://portfolio.bombayv.com')
        result = client.post('/team/api/login', json={'username': user, 'password': 'test-password'})
        self.assertEqual(result.status_code, 200)
        return client

    def decide(self, client, **overrides):
        body = {'version': 1, 'decision': 'approve', 'note': 'Synthetic reviewer checked the fixture.', 'current_sources_checked': True}
        body.update(overrides)
        return client.post('/team/api/guides/fixture/review', json=body)

    def test_anonymous_readers_cannot_see_drafts_or_write(self):
        self.assertEqual(self.client.get('/team/api/guides').json(), [])
        self.assertEqual(self.client.get('/team/api/guides/fixture').status_code, 404)
        self.assertEqual(self.client.get('/team/api/queue').status_code, 401)
        self.assertEqual(self.client.post('/team/api/drafts', json={'prompt': 'test prompt'}).status_code, 401)

    def test_self_approval_is_blocked(self):
        self.assertEqual(self.decide(self.client_as('writer')).status_code, 403)
        self.assertEqual(self.client.get('/team/api/guides').json(), [])

    def test_source_check_and_current_version_required(self):
        reviewer = self.client_as('reviewer')
        self.assertEqual(self.decide(reviewer, current_sources_checked=False).status_code, 422)
        self.assertEqual(self.decide(reviewer, version=9).status_code, 409)
        with app.connect() as db:
            db.execute("UPDATE sources SET hash='hash-2'")
        self.assertEqual(self.decide(reviewer).status_code, 409)

    def test_return_reason_visible_and_draft_stays_private(self):
        reviewer = self.client_as('reviewer')
        result = self.decide(reviewer, decision='return', note='Please correct the unsupported statement.')
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()['state'], 'returned')
        self.assertEqual(self.client.get('/team/api/guides').json(), [])
        self.assertIn('unsupported', reviewer.get('/team/api/guides/fixture').json()['review_note'])

    def test_published_version_can_be_read_and_edit_withdraws_it(self):
        reviewer = self.client_as('reviewer')
        self.assertEqual(self.decide(reviewer).status_code, 200)
        self.assertEqual(len(self.client.get('/team/api/guides').json()), 1)
        self.assertEqual(self.client.get('/team/api/guides/fixture').status_code, 200)
        writer = self.client_as('writer')
        revision = {'version': 2, 'title': 'Updated fixture', 'summary': 'Updated synthetic guide',
                    'claims': [{'text': 'Review required.', 'source_id': 'source'}]}
        result = writer.post('/team/api/guides/fixture/revision', json=revision)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()['state'], 'draft')
        self.assertIsNone(result.json()['reviewer'])
        self.assertEqual(self.client.get('/team/api/guides').json(), [])
        self.assertEqual(self.decide(writer, version=3).status_code, 403)

    def test_missing_or_unknown_citation_rejected(self):
        writer = self.client_as('writer')
        revision = {'version': 1, 'title': 'Bad citation', 'summary': 'Synthetic test',
                    'claims': [{'text': 'Unsupported.', 'source_id': 'unknown'}]}
        self.assertEqual(writer.post('/team/api/guides/fixture/revision', json=revision).status_code, 422)
        revision['claims'] = []
        self.assertEqual(writer.post('/team/api/guides/fixture/revision', json=revision).status_code, 422)

    def test_same_url_source_change_hides_published_output(self):
        self.assertEqual(self.decide(self.client_as('reviewer')).status_code, 200)
        with app.connect() as db:
            db.execute("UPDATE sources SET hash='same-url-new-content'")
        self.assertEqual(self.client.get('/team/api/guides').json(), [])
        self.assertEqual(self.client.get('/team/api/guides/fixture').status_code, 404)

    def test_concurrent_reviews_cannot_overwrite_each_other(self):
        first, second = self.client_as('reviewer'), self.client_as('other')
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(self.decide, [first, second]))
        self.assertEqual(sorted(result.status_code for result in results), [200, 409])

    def test_import_withdraws_affected_published_guide(self):
        self.assertEqual(self.decide(self.client_as('reviewer')).status_code, 200)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'sources').mkdir()
            record = {'id': 'source', 'title': 'Updated fixture', 'url': 'https://example.test/source',
                      'section': 'Fixture section', 'text': 'Changed synthetic evidence.',
                      'accessed': '2026-12-07', 'permission': 'Synthetic test fixture'}
            (root / 'sources/manifest.json').write_text(json.dumps([record]))
            with patch.object(app, 'ROOT', root), patch.object(app, 'embedding', return_value=[0.0]*768):
                result = app.import_sources()
        self.assertEqual(result['invalidated_guides'], 1)
        self.assertEqual(self.client.get('/team/api/guides').json(), [])
        row = self.client_as('reviewer').get('/team/api/guides/fixture').json()
        self.assertEqual(row['state'], 'needs_review')

    def test_permissions_and_request_limits(self):
        self.assertEqual(self.client.post('/team/api/import').status_code, 404)
        self.assertEqual(self.client.get('/team/.env').status_code, 422)
        self.assertEqual(self.client.post('/team/api/login', json={'username': 'writer', 'password': 'bad'}).status_code, 401)
        self.assertEqual(self.client.post('/team/api/login', json={'username': 'writer','password':'test-password'}, headers={'Origin':'https://evil.example'}).status_code, 403)
        self.assertEqual(self.client.post('/team/api/login', content=b'x'*30001).status_code, 413)
        signed = self.client_as('reviewer')
        signed.post('/team/api/logout', json={})
        self.assertEqual(signed.get('/team/api/queue').status_code, 401)

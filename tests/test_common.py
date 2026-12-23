import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from engine import create_app
import project
class TestSupport:
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.db=Path(self.temp.name)/"test.sqlite3"
        self.client=TestClient(create_app(project,self.db))
    def tearDown(self):
        self.client.close()
        self.temp.cleanup()

class CommonTest(TestSupport, unittest.TestCase):
    def test_health_frontend_and_schema(self):
        self.assertEqual(self.client.get("/health").json()["status"],"ok")
        self.assertEqual(self.client.get("/").status_code,200)
        self.assertIn('id="shell"',self.client.get("/").text)
        self.assertEqual(self.client.get("/static/app.js").status_code,200)
        self.assertEqual(self.client.get("/openapi.json").status_code,200)
        self.assertEqual(self.client.get("/api/schema").json()["name"],project.CONFIG["name"])
    def test_sqlite_persistence_seeded_once(self):
        first=self.client.get("/api/state").json()
        with TestClient(create_app(project,self.db)) as second:
            self.assertEqual(second.get("/api/state").json(),first)
    def test_unknown_route_and_invalid_fields(self):
        self.assertEqual(self.client.post("/api/actions/unknown",json={}).status_code,404)
        self.assertEqual(self.client.post("/api/records/unknown",json={}).status_code,404)
        name=next(n for n,e in project.CONFIG["entities"].items() if e["creatable"])
        self.assertEqual(self.client.post("/api/records/"+name,json={"unexpected":True}).status_code,400)

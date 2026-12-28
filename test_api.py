# © 2026 Dinesan Salimkumar. All rights reserved for original contributions.
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch
from fastapi.testclient import TestClient
import main


class Inventory(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(patch.object(main.db, "DB_PATH", tmp.name + "/test.db"))
        self.client = self.enterContext(TestClient(main.app))

    def draft(self, text="Reserve DemoBlue quantity 8"):
        return self.client.post("/api/prescriptions/analyze", json={"instruction":text})

    def confirm(self, response):
        return self.client.post("/api/prescriptions/confirm", json={"token":response.json()["token"]})

    def test_replay(self):
        draft = self.draft()
        self.assertEqual(self.confirm(draft).json()["status"], "SIMULATED")
        self.assertEqual(self.confirm(draft).status_code, 409)
        self.assertEqual(len(main.db.get_all_prescriptions()), 1)

    def test_stale_stock(self):
        a, b = self.draft(), self.draft()
        self.assertEqual(self.confirm(a).status_code, 200)
        self.assertEqual(self.confirm(b).status_code, 409)
        self.assertEqual(main.db.search_medicines("DemoBlue")[0]["stock_available"], 4)

    def test_block(self):
        for text in ["Reserve DemoGold quantity 1", "Reserve Missing quantity 5",
                     "Reserve DemoMint quantity 0"]:
            self.assertIn(self.draft(text).status_code, [409,422])

    def test_expiry(self):
        draft = self.draft()
        with patch("main.monotonic", return_value=1e25):
            self.assertEqual(self.confirm(draft).status_code, 409)

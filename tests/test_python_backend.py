import os
import unittest
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from backend.app import app, load_config

USER_ID = "00000000-0000-0000-0000-000000000001"


class SupabaseStub:
    def __init__(self, user=None, profiles=None, error=None):
        self.user = user if user is not None else httpx.Response(200, json={"id": USER_ID})
        self.profiles = profiles if profiles is not None else httpx.Response(
            200, json=[{"id": USER_ID, "role": "produksi", "is_active": True}]
        )
        self.error = error
        self.calls = []

    async def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        if self.error:
            raise self.error
        return self.user if url.endswith("/auth/v1/user") else self.profiles


class BackendTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {
            "SUPABASE_URL": "https://example.supabase.co",
            "SUPABASE_PUBLISHABLE_KEY": "sb_publishable_test",
        })
        self.env.start()
        self.client = TestClient(app)
        self.client.__enter__()
        self.stub = SupabaseStub()
        app.state.http_client = self.stub

    def tearDown(self):
        self.client.__exit__(None, None, None)
        self.env.stop()

    def test_serves_erp_and_health(self):
        self.assertEqual(self.client.get("/api/health").json(), {"status": "ok"})
        page = self.client.get("/")
        self.assertEqual(page.status_code, 200)
        self.assertIn("<html", page.text.lower())
        self.assertEqual(self.client.get("/backend/app.py").status_code, 404)

    def test_requires_bearer_token_before_contacting_supabase(self):
        for value in (None, "Basic token", "Bearer", "Bearer token extra"):
            headers = {"Authorization": value} if value is not None else {}
            self.assertEqual(self.client.get("/api/session", headers=headers).status_code, 401)
        self.assertEqual(self.stub.calls, [])

    def test_checks_session_and_profile_using_caller_token(self):
        result = self.client.get("/api/session", headers={"Authorization": "Bearer user-token"})
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json(), {"user_id": USER_ID, "role": "produksi"})
        self.assertEqual(result.headers["cache-control"], "no-store")
        self.assertEqual(len(self.stub.calls), 2)
        for _, options in self.stub.calls:
            self.assertEqual(options["headers"]["Authorization"], "Bearer user-token")
        self.assertEqual(self.stub.calls[1][1]["params"]["id"], f"eq.{USER_ID}")

    def test_rejects_invalid_sessions_and_inactive_or_other_profiles(self):
        cases = [
            (SupabaseStub(user=httpx.Response(401)), 401),
            (SupabaseStub(user=httpx.Response(200, json={"id": "invalid"})), 502),
            (SupabaseStub(profiles=httpx.Response(200, json=[])), 403),
            (SupabaseStub(profiles=httpx.Response(200, json=[
                {"id": USER_ID, "role": "admin", "is_active": False}
            ])), 403),
            (SupabaseStub(profiles=httpx.Response(200, json=[
                {"id": "00000000-0000-0000-0000-000000000002", "role": "admin", "is_active": True}
            ])), 403),
            (SupabaseStub(error=httpx.ConnectError("unavailable")), 503),
            (SupabaseStub(error=httpx.ReadTimeout("timeout")), 504),
        ]
        for stub, expected in cases:
            with self.subTest(expected=expected):
                app.state.http_client = stub
                result = self.client.get("/api/session", headers={"Authorization": "Bearer user-token"})
                self.assertEqual(result.status_code, expected)

    def test_requires_https_and_publishable_key(self):
        with patch.dict(os.environ, {"SUPABASE_URL": "http://example.test"}):
            with self.assertRaises(RuntimeError):
                load_config()
        with patch.dict(os.environ, {"SUPABASE_PUBLISHABLE_KEY": "sb_secret_test"}):
            with self.assertRaises(RuntimeError):
                load_config()


if __name__ == "__main__":
    unittest.main()

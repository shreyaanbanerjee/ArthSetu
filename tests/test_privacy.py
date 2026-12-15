"""Visitors must never see each other's data."""

from __future__ import annotations

import json
import unittest
from unittest.mock import patch

from starlette.testclient import TestClient

from core.guardrails import _redact_pii
from core.identity import COOKIE_NAME, visitor_id
from core.memory import get_recent_context
from main import allowed_origins, app

SECRET = "my rent is overdue and the landlord is Zubin"


def _echo_graph(state: dict) -> dict:
    """Stand in for the agents: mark the message as a scam so it reaches every report."""
    return {**state, "final_response": "ok", "intent": "general", "scam_detected": True}


class TestVisitorIsolation(unittest.TestCase):
    def setUp(self):
        patcher = patch("main.graph.invoke", side_effect=_echo_graph)
        patcher.start()
        self.addCleanup(patcher.stop)
        dynamo = patch("tools.aws_tools._get_dynamodb", return_value=None)
        dynamo.start()
        self.addCleanup(dynamo.stop)
        self.alice = TestClient(app)
        self.bob = TestClient(app)

    def _chat(self, client: TestClient, **body) -> dict:
        response = client.post("/api/v1/chat", json={"message": SECRET, **body})
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_visitors_get_different_private_ids(self):
        alice = self._chat(self.alice)["user_id"]
        self.assertNotEqual(alice, self._chat(self.bob)["user_id"])
        self.assertEqual(alice, self._chat(self.alice)["user_id"])

    def test_client_supplied_user_id_is_ignored(self):
        alice = self._chat(self.alice)["user_id"]
        for claimed in ("citizen_default", alice):
            self.assertNotIn(self._chat(self.bob, user_id=claimed)["user_id"], ("citizen_default", alice))

    def test_history_and_llm_context_are_not_shared(self):
        alice = self._chat(self.alice)["user_id"]
        self.assertEqual(self.alice.get("/api/v1/history/me").json()[0]["query"], SECRET)
        self.assertEqual(self.bob.get("/api/v1/history/me").json(), [])
        self.assertIn(SECRET, get_recent_context(alice))
        self.assertEqual(get_recent_context(visitor_id(self.bob.cookies[COOKIE_NAME])), "")

    def test_another_visitors_data_is_forbidden(self):
        alice = self._chat(self.alice)["user_id"]
        self._chat(self.bob)
        for kind in ("profile", "session", "history"):
            for user_id in (alice, "citizen_default"):
                with self.subTest(kind=kind, user_id=user_id):
                    self.assertEqual(self.bob.get(f"/api/v1/{kind}/{user_id}").status_code, 403)
        self.assertEqual(self.bob.post(f"/api/v1/profile/{alice}", json={"occupation": "x"}).status_code, 403)
        self.assertEqual(self.alice.get(f"/api/v1/history/{alice}").status_code, 200)

    def test_profile_updates_cannot_change_the_owner(self):
        alice = self._chat(self.alice)["user_id"]
        saved = self.bob.post("/api/v1/profile/me", json={"user_id": alice, "occupation": "tailor"}).json()
        self.assertNotEqual(saved["user_id"], alice)
        self.assertNotEqual(self.alice.get("/api/v1/profile/me").json().get("occupation"), "tailor")

    def test_public_statistics_hold_no_messages_or_ids(self):
        alice = self._chat(self.alice)["user_id"]
        from core.cedar_engine import evaluate_action
        evaluate_action("InitiateUPILitePayment", user_id=alice, threat_level="CRITICAL")
        for path in ("scam-network/stats", "cedar/stats", "system/status"):
            with self.subTest(path=path):
                text = json.dumps(self.bob.get(f"/api/v1/{path}").json())
                self.assertNotIn("landlord", text)
                self.assertNotIn(alice, text)

    def test_audit_log_shows_only_own_decisions(self):
        from core.cedar_engine import evaluate_action
        alice = self._chat(self.alice)["user_id"]
        evaluate_action("InitiateUPILitePayment", user_id=alice, threat_level="CRITICAL")
        self.assertEqual(self.alice.get("/api/v1/cedar/audit").json()["count"], 1)
        self.assertEqual(self.bob.get(f"/api/v1/cedar/audit?user_id={alice}").json()["count"], 0)
        self.assertEqual(self.bob.get("/api/v1/cedar/audit?limit=abc").status_code, 200)

    def test_errors_do_not_leak_details(self):
        with patch("main.graph.invoke", side_effect=RuntimeError("db password is hunter2")):
            with self.assertLogs("arthsetu.api", level="ERROR"):
                self.assertNotIn("hunter2", json.dumps(self._chat(self.alice)))


class TestVisitorCookie(unittest.TestCase):
    def test_cookie_flags(self):
        response = TestClient(app).get("/api/v1/profile/me")
        cookie = response.headers["set-cookie"]
        for flag in ("HttpOnly", "SameSite=Lax", "Path=/api"):
            self.assertIn(flag, cookie)
        self.assertNotIn("Secure", cookie)
        secure = TestClient(app).get("/api/v1/profile/me", headers={"X-Forwarded-Proto": "https"})
        self.assertIn("Secure", secure.headers["set-cookie"])

    def test_stored_id_does_not_reveal_the_token(self):
        client = TestClient(app)
        profile = client.get("/api/v1/profile/me").json()
        self.assertNotIn(client.cookies[COOKIE_NAME], json.dumps(profile))

    def test_malformed_token_is_replaced(self):
        response = TestClient(app).get("/api/v1/profile/me", headers={"Cookie": f"{COOKIE_NAME}=guess"})
        self.assertIn(COOKIE_NAME, response.headers["set-cookie"])

    def test_other_sites_cannot_read_responses(self):
        self.assertNotIn("*", allowed_origins)
        response = TestClient(app).get("/api/v1/profile/me", headers={"Origin": "https://evil.example"})
        self.assertNotIn("access-control-allow-origin", response.headers)


class TestNumberMasking(unittest.TestCase):
    def test_cards_and_accounts_are_masked(self):
        for number in ("4111 1111 1111 1111", "5500-0000-0000-0004", "3782 822463 10005", "123456789012345"):
            with self.subTest(number=number):
                redacted, found = _redact_pii(f"charge {number} now")
                self.assertTrue(found)
                self.assertNotRegex(redacted, r"\d")

    def test_phone_numbers_and_amounts_are_kept(self):
        text = "Call 9876543210 or +91 9876543210 and pay Rs 50000"
        self.assertEqual(_redact_pii(text), (text, False))


if __name__ == "__main__":
    unittest.main()

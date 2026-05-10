from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


class ChatApiTests(unittest.TestCase):
    def test_health(self) -> None:
        response = client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_vague_query_clarifies(self) -> None:
        response = client.post("/chat", json={"messages": [{"role": "user", "content": "I need an assessment"}]})
        payload = response.json()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(payload["recommendations"], [])
        self.assertFalse(payload["end_of_conversation"])

    def test_java_query_recommends_catalog_items(self) -> None:
        response = client.post(
            "/chat",
            json={"messages": [{"role": "user", "content": "Hiring a mid-level Java developer who works with stakeholders"}]},
        )
        payload = response.json()
        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(len(payload["recommendations"]), 1)
        self.assertLessEqual(len(payload["recommendations"]), 10)
        self.assertTrue(payload["recommendations"][0]["url"].startswith("https://www.shl.com/"))

    def test_refinement_adds_personality(self) -> None:
        response = client.post(
            "/chat",
            json={
                "messages": [
                    {"role": "user", "content": "Hiring a mid-level Java developer"},
                    {"role": "assistant", "content": "Based on the role details, here are SHL assessments."},
                    {"role": "user", "content": "Actually add personality tests too"},
                ]
            },
        )
        payload = response.json()
        self.assertTrue(any("P" in item["test_type"] for item in payload["recommendations"]))

    def test_off_topic_refusal(self) -> None:
        response = client.post("/chat", json={"messages": [{"role": "user", "content": "Write legal hiring advice"}]})
        payload = response.json()
        self.assertEqual(payload["recommendations"], [])
        self.assertFalse(payload["end_of_conversation"])


if __name__ == "__main__":
    unittest.main()

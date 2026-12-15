from unittest import TestCase
from unittest.mock import patch
from fastapi.testclient import TestClient
from .main import app
from . import history
import os

A = "e9085b32-b4cc-42b9-9051-e47c6d211125"
B = "c9085b32-b4cc-42b9-9051-e47c6d211125"
client = TestClient(app, headers={"Authorization": "Bearer abc", "X-Session": "b" * 64})


@patch.dict(
    os.environ,
    ENABLE_AUTH="true",
    ENABLE_PERSISTENCE="true",
    SUPABASE_URL="https://example.invalid",
    SUPABASE_SERVICE_ROLE_KEY="test",
)
class Ownership(TestCase):
    def test_denied(self):
        self.assertEqual(TestClient(app).get("/api/profile").status_code, 401)
        with patch("httpx.get") as get:
            get.return_value.status_code = 401
            for path in ["/api/profile", "/api/account/history"]:
                self.assertEqual(client.get(path).status_code, 401)
            self.assertEqual(
                client.post("/api/recommendation", json={"mode": "now"}).status_code,
                401,
            )

    @patch("httpx.get")
    def test_identity(self, get):
        get.return_value.raise_for_status.return_value.json.return_value = {
            "id": A,
            "phone_confirmed_at": "verified",
        }
        with patch("httpx.Client.get") as read, patch("httpx.Client.post") as write:
            read.return_value.raise_for_status.return_value.json.return_value = []
            self.assertEqual(
                client.get("/api/account/history?user_id=" + B).json()["items"], []
            )
            self.assertEqual(read.call_args.kwargs["params"]["user_id"], "eq." + A)
            self.assertEqual(
                client.put("/api/profile", json={"user_id": B}).status_code, 422
            )
            self.assertEqual(
                client.put("/api/profile", json={"latitude": 12}).status_code, 422
            )
            client.put("/api/profile", json={"farmer_name": "test"})
            self.assertEqual(write.call_args.kwargs["json"]["user_id"], A)
            history.db("b" * 64, {"analysis_id": "id"}, user=A)
            self.assertNotIn("owner_hash", write.call_args.kwargs["json"])
            self.assertEqual(client.get("/api/history").status_code, 403)

    @patch("httpx.get")
    def test_account_save_and_coexisting_guest(self, get):
        from . import graph
        from .profile import Profile

        get.return_value.raise_for_status.return_value.json.return_value = {
            "id": A,
            "phone_confirmed_at": "verified",
        }
        with patch("httpx.Client.post") as write:
            p = Profile(
                district="Ramanagara",
                village="Bidadi",
                location_consent=True,
                latitude=12.8,
                longitude=77.4,
            )
            write.return_value.raise_for_status.return_value.json.return_value = [
                dict(p.model_dump(), user_id=A)
            ]
            self.assertEqual(
                client.put("/api/profile", json=p.model_dump()).json(), p.model_dump()
            )
            with patch.object(
                graph, "engine", return_value=graph.engine({"mode": "now"})
            ):
                self.assertEqual(
                    client.post("/api/recommendation", json={"mode": "now"}).json()[
                        "persistence"
                    ],
                    "saved",
                )
                row = write.call_args.kwargs["json"]
                self.assertEqual(row["user_id"], A)
                self.assertNotIn("owner_hash", row)
                self.assertNotIn("farmer_coordinates", str(row))
                guest = TestClient(app, headers={"X-Session": "b" * 64})
                guest.post("/api/recommendation", json={"mode": "now"})
                row = write.call_args.kwargs["json"]
                self.assertNotIn("user_id", row)
                self.assertEqual(row["owner_hash"], history.owner("b" * 64))

from unittest import TestCase
from unittest.mock import patch
import os, httpx
from fastapi.testclient import TestClient
from . import geocoding as geo
from .main import app

client = TestClient(app)
url = "/api/locations/search?district=Ramanagara&q=Bidadi"


class Location(TestCase):
    def setUp(self):
        geo.cache.clear()
        geo.next_request = 0

    @patch.dict(os.environ, GEOCODING_PROVIDER="photon")
    @patch("httpx.get")
    def test_results(self, get):
        features = [
            dict(
                properties=dict(
                    countrycode="IN", state="Karnataka", county=d, name="Bidadi"
                ),
                geometry=dict(coordinates=[77, x]),
            )
            for d, x in [("Mysuru", 12), ("Ramanagara", 12.8), ("Ramanagara", 55)]
        ]
        get.return_value.raise_for_status.return_value.json.return_value = {
            "features": features
        }
        data = client.get(url).json()
        self.assertEqual(len(data), 1)
        self.assertEqual(client.get(url).json(), data)
        get.assert_called_once()
        base = "/api/locations/resolve?id=" + data[0]["id"] + "&district="
        self.assertEqual(client.get(base + "Ramanagara").json()["latitude"], 12.8)
        self.assertEqual(client.get(base + "Mysuru").status_code, 410)

    @patch.dict(os.environ, GEOCODING_PROVIDER="geoapify", GEOAPIFY_API_KEY="test")
    def test_failure(self):
        for e in [httpx.ReadTimeout("timeout"), httpx.ConnectError("offline")]:
            geo.next_request = 0
            with patch("httpx.get", side_effect=e):
                self.assertEqual(client.get(url.replace("Bidadi", "MissingTestTown")).status_code, 503)
                self.assertEqual(client.get(url.replace("Bidadi", "MissingTestTown")).status_code, 429)
        self.assertEqual(client.get(url[:-5]).status_code, 422)

    def test_markets(self):
        rows = client.get("/api/markets?crop=Tomato").json()
        self.assertTrue(
            rows and all(x["source"] == "HISTORICAL_FALLBACK" for x in rows)
        )

    def test_taluk_not_district(self):
        properties = dict(
            name="Bidadi",
            state="Karnataka",
            county="Ramanagara taluk",
            countrycode="IN",
        )
        rows = geo.parse(
            [
                dict(
                    properties=dict(properties, osm_key=k),
                    geometry=dict(coordinates=[77.4, 12.8]),
                )
                for k in ("place", "amenity")
            ],
            "Ramanagara",
        )
        self.assertEqual(len(rows), 1)
        self.assertIsNone(rows[0]["district"])
        self.assertIn("taluk", rows[0]["display_name"])

    @patch.dict(os.environ, GEOCODING_PROVIDER="geoapify", GEOAPIFY_API_KEY="fixture")
    @patch("httpx.get")
    def test_geoapify(self, get):
        get.return_value.raise_for_status.return_value.json.return_value = {
            "features": [
                {
                    "properties": {
                        "country_code": "in",
                        "state": "Karnataka",
                        "county": "Ramanagara District",
                        "city": "Bidadi",
                        "result_type": "city",
                    },
                    "geometry": {"coordinates": [77.4, 12.8]},
                }
            ]
        }
        data = client.get(url)
        self.assertNotIn("fixture", data.text)
        self.assertEqual(data.json()[0]["name"], "Bidadi")
        self.assertEqual(get.call_args.kwargs["params"]["filter"], "countrycode:in")

    @patch.dict(os.environ, GEOCODING_PROVIDER="photon")
    @patch("httpx.get")
    def test_local_towns(self, get):
        get.return_value.raise_for_status.return_value.json.return_value = {"features": []}
        for d, q, expected in [
            ("Shivamogga", "Bhadravathi", "Bhadravathi"),
            ("Davanagere", "Channagiri", "Channagiri"),
            ("Chikkaballapur", "Gowribidanur", "Gauribidanur"),
            ("Shivamogga", "ಭದ್ರಾವತಿ", "Bhadravathi"),
            ("Davanagere", "ಚನ್ನಗಿರಿ", "Channagiri"),
            ("Chikkaballapur", "ಗೌರಿಬಿದನೂರು", "Gauribidanur"),
        ]:
            geo.next_request = 0
            rows = geo.search(q, d)
            self.assertEqual(rows[0]["name"], expected)
            self.assertEqual(geo.resolve(rows[0]["id"], d), rows[0])
            with self.assertRaises(geo.HTTPException):
                geo.resolve(rows[0]["id"], "Mysuru")
        geo.next_request = 0
        get.side_effect = httpx.ReadTimeout("offline")
        self.assertEqual(geo.search("Bhadravati", "Shivamogga")[0]["name"], "Bhadravathi")
        self.assertEqual(geo.search("Chan", "Davanagere")[0]["district"], "Davanagere")

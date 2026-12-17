import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT / "backend"))

import app

with open(PROJECT / "data/open_meteo_sample.json", encoding="utf-8") as f:
    SAMPLE_FORECASTS = json.load(f)


def make_event(method, path, body=None):
    event = {
        "requestContext": {"http": {"method": method}},
        "rawPath": path,
    }

    if body is not None:
        event["body"] = json.dumps(body)

    return event


class MargMargBackendTests(unittest.TestCase):

    def test_health_endpoint(self):
        result = app.lambda_handler(
            make_event("GET", "/health"), None
        )
        self.assertEqual(result["statusCode"], 200)

    def test_unknown_endpoint(self):
        result = app.lambda_handler(
            make_event("GET", "/unknown"), None
        )
        self.assertEqual(result["statusCode"], 404)

    def test_cors_preflight(self):
        result = app.lambda_handler(
            make_event("OPTIONS", "/briefing"), None
        )
        self.assertEqual(result["statusCode"], 204)

    def test_missing_request_body(self):
        result = app.lambda_handler(
            make_event("POST", "/briefing"), None
        )
        self.assertEqual(result["statusCode"], 400)

    def test_invalid_date(self):
        result = app.lambda_handler(
            make_event("POST", "/briefing", {
                "departure_date": "not-a-date"
            }), None
        )
        self.assertEqual(result["statusCode"], 400)

    def test_invalid_speed(self):
        result = app.lambda_handler(
            make_event("POST", "/briefing", {
                "departure_date": "2026-12-23",
                "average_speed_kmh": 999
            }), None
        )
        self.assertEqual(result["statusCode"], 400)

    def test_valid_briefing_with_saved_forecast(self):
        request = make_event("POST", "/briefing", {
            "departure_date": "2026-12-23",
            "departure_times": ["00:00", "02:00", "04:00"],
            "average_speed_kmh": 80
        })

        with patch(
            "app.fetch_forecasts",
            return_value=SAMPLE_FORECASTS
        ):
            result = app.lambda_handler(request, None)

        self.assertEqual(result["statusCode"], 200)

        body = json.loads(result["body"])
        self.assertEqual(len(body["departure_options"]), 3)

        for option in body["departure_options"]:
            self.assertEqual(len(option["waypoints"]), 4)

        self.assertEqual(
            body["forecast_metadata"]["provider"],
            "Open-Meteo"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)

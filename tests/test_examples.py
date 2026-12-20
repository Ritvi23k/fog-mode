"""Regression tests for Fog Mode's historical journeys. Uses only Python's standard library."""
import json
import os
from pathlib import Path
import unittest
from urllib.request import Request, urlopen

CASES = json.loads((Path(__file__).resolve().parents[1] / "frontend/src/examples.json").read_text())
BASE = os.environ.get("FOG_URL", "https://oo0lr8cpd6.execute-api.ap-southeast-2.amazonaws.com").rstrip("/")


def post(route, payload):
    request = Request(BASE + "/api/" + route, json.dumps(payload).encode(),
                      {"Content-Type": "application/json"})
    with urlopen(request, timeout=35) as response:
        return json.load(response)


class JourneyTests(unittest.TestCase):
    def journey(self, name):
        case = next(c for c in CASES["connections"] if c["name"] == name)
        query = case["input"]
        result = post("assess", query)
        self.assertEqual([leg["number"] for leg in result["legs"]], query["numbers"])
        self.assertEqual(result["required"], query["minutes"] + query["travel"])
        for key, value in case["expected"].items():
            self.assertAlmostEqual(result[key], value, delta=0.00001, msg=key)
        for minutes, expected in case.get("walks", {}).items():
            with self.subTest(walking=minutes):
                changed = post("assess", dict(query, minutes=int(minutes)))
                self.assertAlmostEqual(changed["missProbability"], expected, delta=0.00001)

    def test_mathura_shortfall(self):
        self.journey("Mathura")

    def test_kanpur_walking_time(self):
        self.journey("Kanpur")

    def test_delhi_cross_station(self):
        self.journey("Delhi")

    def test_single_arrival(self):
        case = CASES["single"]
        event = post("forecast", case["input"])["v5"]["events"][0]
        self.assertEqual(event["station"], case["input"]["station"])
        for key, value in case["expected"].items():
            self.assertEqual(event[key], value)

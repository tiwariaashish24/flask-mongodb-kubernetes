"""Opt-in end-to-end integration tests against a running Flask + MongoDB stack.

Run manually with:
    $env:RUN_INTEGRATION_TESTS = "1"
    $env:APP_BASE_URL = "http://127.0.0.1:5000"   # optional
    .\\venv\\Scripts\\python.exe -m unittest tests/test_integration.py -v
"""

import json
import os
import unittest
import urllib.error
import urllib.request
import uuid

RUN_INTEGRATION = os.environ.get("RUN_INTEGRATION_TESTS") == "1"
BASE_URL = os.environ.get("APP_BASE_URL", "http://127.0.0.1:5000").rstrip("/")


def _request(method, path, body=None, content_type=None, timeout=10):
    """Send an HTTP request using Python's standard library and return (status, headers, text)."""
    url = f"{BASE_URL}{path}"
    data = None
    headers = {}
    if body is not None:
        if isinstance(body, (dict, list)):
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = content_type or "application/json"
        elif isinstance(body, str):
            data = body.encode("utf-8")
            if content_type:
                headers["Content-Type"] = content_type
        else:
            data = body
            if content_type:
                headers["Content-Type"] = content_type

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers), resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers), exc.read().decode("utf-8")


@unittest.skipUnless(
    RUN_INTEGRATION,
    "Integration tests are opt-in. Set RUN_INTEGRATION_TESTS=1 with Flask and MongoDB running.",
)
class FlaskMongoIntegrationTestCase(unittest.TestCase):
    """Real HTTP integration tests executed against a live Flask + MongoDB instance."""

    def test_index_returns_welcome_and_timestamp(self):
        """GET / returns HTTP 200 and plain-text welcome message with timestamp."""
        status, headers, body = _request("GET", "/")
        self.assertEqual(status, 200)
        self.assertTrue(headers.get("Content-Type", "").startswith("text/plain"))
        self.assertRegex(
            body,
            r"^Welcome to the Flask app! The current time is: \d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} UTC$",
        )

    def test_health_returns_ok(self):
        """GET /health returns HTTP 200."""
        status, _, body = _request("GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body), {"status": "ok"})

    def test_ready_returns_connected(self):
        """GET /ready returns HTTP 200 when MongoDB is reachable."""
        status, _, body = _request("GET", "/ready")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body), {"status": "ready", "database": "connected"})

    def test_post_and_get_multiple_distinct_documents(self):
        """POST /data inserts distinct JSON objects and GET /data retrieves them without _id."""
        run_id = uuid.uuid4().hex
        doc_a = {"test_run": run_id, "seq": 1, "label": "alpha", "value": 10.5}
        doc_b = {"test_run": run_id, "seq": 2, "label": "beta", "nested": {"ok": True}}

        for doc in (doc_a, doc_b):
            status, _, body = _request("POST", "/data", body=doc)
            self.assertEqual(status, 201)
            self.assertEqual(json.loads(body), {"status": "Data inserted"})

        status, _, body = _request("GET", "/data")
        self.assertEqual(status, 200)
        docs = json.loads(body)
        self.assertIsInstance(docs, list)
        self.assertTrue(all("_id" not in d for d in docs), "Internal _id must be excluded")

        matched = [d for d in docs if d.get("test_run") == run_id]
        self.assertEqual(len(matched), 2)
        self.assertIn(doc_a, matched)
        self.assertIn(doc_b, matched)

    def test_post_empty_json_object_succeeds(self):
        """POST /data accepts an empty JSON object without requiring a schema."""
        status, _, body = _request("POST", "/data", body={})
        self.assertEqual(status, 201)
        self.assertEqual(json.loads(body), {"status": "Data inserted"})

    def test_post_rejects_invalid_and_non_object_json(self):
        """POST /data returns HTTP 400 for malformed, empty, or non-object JSON payloads."""
        invalid_cases = [
            ("{bad-json", "application/json"),
            ("", "application/json"),
            ('["list", "not", "object"]', "application/json"),
            ('"string-value"', "application/json"),
            ("42", "application/json"),
            ("plain text", "text/plain"),
        ]
        for raw_body, content_type in invalid_cases:
            with self.subTest(body=raw_body, content_type=content_type):
                status, _, body = _request("POST", "/data", body=raw_body, content_type=content_type)
                self.assertEqual(status, 400)
                parsed = json.loads(body)
                self.assertIn("error", parsed)


if __name__ == "__main__":
    unittest.main()

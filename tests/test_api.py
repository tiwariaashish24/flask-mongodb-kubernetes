"""Unit tests for the Flask REST API with mocked MongoDB operations."""

import unittest
from unittest.mock import MagicMock, patch

from pymongo.errors import ConnectionFailure

import app as app_module


class FlaskApiTestCase(unittest.TestCase):
    """Test suite verifying the mandatory assignment API contract."""

    def setUp(self):
        """Create a Flask test client before each test."""
        app_module.app.config["TESTING"] = True
        self.client = app_module.app.test_client()

    def test_index_returns_welcome_message_with_timestamp(self):
        """GET / returns HTTP 200 with plain-text welcome message and timestamp."""
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.content_type.startswith("text/plain"))
        body = response.get_data(as_text=True)
        self.assertTrue(body.startswith("Welcome to the Flask app! The current time is: "))
        self.assertRegex(
            body,
            r"^Welcome to the Flask app! The current time is: \d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} UTC$",
        )

    @patch.object(app_module, "collection")
    def test_post_data_accepts_valid_json_object(self, mock_collection):
        """POST /data accepts an arbitrary JSON object and returns HTTP 201."""
        payload = {"sensor": "temp-1", "value": 24.5, "active": True}

        response = self.client.post("/data", json=payload)

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.get_json(), {"status": "Data inserted"})
        mock_collection.insert_one.assert_called_once_with(payload)

    @patch.object(app_module, "collection")
    def test_post_data_accepts_empty_json_object(self, mock_collection):
        """POST /data does not require any custom schema or name field."""
        response = self.client.post("/data", json={})

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.get_json(), {"status": "Data inserted"})
        mock_collection.insert_one.assert_called_once_with({})

    @patch.object(app_module, "collection")
    def test_post_data_rejects_invalid_json(self, mock_collection):
        """POST /data returns HTTP 400 for malformed, missing, or non-object JSON."""
        bad_requests = [
            {"data": "{invalid-json", "content_type": "application/json"},
            {"data": "", "content_type": "application/json"},
            {"data": '["not", "an", "object"]', "content_type": "application/json"},
            {"data": '"just-a-string"', "content_type": "application/json"},
            {"data": "123", "content_type": "application/json"},
            {"data": "plain text", "content_type": "text/plain"},
        ]

        for req in bad_requests:
            with self.subTest(req=req):
                response = self.client.post("/data", **req)
                self.assertEqual(response.status_code, 400)
                self.assertIn("error", response.get_json())

        mock_collection.insert_one.assert_not_called()

    @patch.object(app_module, "collection")
    def test_post_data_handles_database_failure(self, mock_collection):
        """POST /data returns HTTP 503 and hides sensitive details on DB errors."""
        mock_collection.insert_one.side_effect = ConnectionFailure(
            "mongodb://secret_user:secret_pass@mongo:27017/ unreachable"
        )

        response = self.client.post("/data", json={"key": "value"})

        self.assertEqual(response.status_code, 503)
        body = response.get_json()
        self.assertIn("error", body)
        self.assertNotIn("secret_pass", str(body))
        self.assertNotIn("secret_user", str(body))

    @patch.object(app_module, "collection")
    def test_get_data_returns_json_array_excluding_id(self, mock_collection):
        """GET /data requests _id exclusion and returns documents as a JSON array."""
        mock_collection.find.return_value = [
            {"sensor": "temp-1", "value": 24.5},
            {"city": "Bengaluru", "count": 42},
        ]

        response = self.client.get("/data")

        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIsInstance(data, list)
        self.assertEqual(len(data), 2)
        for doc in data:
            self.assertNotIn("_id", doc)
        mock_collection.find.assert_called_once_with({}, {"_id": 0})

    @patch.object(app_module, "collection")
    def test_get_data_returns_empty_array_when_collection_empty(self, mock_collection):
        """GET /data returns HTTP 200 and [] when no documents exist."""
        mock_collection.find.return_value = []

        response = self.client.get("/data")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), [])
        mock_collection.find.assert_called_once_with({}, {"_id": 0})

    @patch.object(app_module, "collection")
    def test_get_data_handles_database_failure(self, mock_collection):
        """GET /data returns HTTP 503 and hides sensitive details on DB errors."""
        mock_collection.find.side_effect = ConnectionFailure(
            "auth error for mongodb://admin:hunter2@mongo:27017/"
        )

        response = self.client.get("/data")

        self.assertEqual(response.status_code, 503)
        body = response.get_json()
        self.assertIn("error", body)
        self.assertNotIn("hunter2", str(body))
        self.assertNotIn("admin", str(body))

    def test_health_endpoint_does_not_require_database(self):
        """GET /health returns HTTP 200 without invoking MongoDB."""
        with patch.object(app_module, "client") as mock_client:
            response = self.client.get("/health")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.get_json(), {"status": "ok"})
            mock_client.admin.command.assert_not_called()

    @patch.object(app_module, "client")
    def test_ready_endpoint_success(self, mock_client):
        """GET /ready returns HTTP 200 when MongoDB ping succeeds."""
        mock_client.admin.command = MagicMock(return_value={"ok": 1})

        response = self.client.get("/ready")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"status": "ready", "database": "connected"})
        mock_client.admin.command.assert_called_once_with("ping")

    @patch.object(app_module, "client")
    def test_ready_endpoint_failure(self, mock_client):
        """GET /ready returns HTTP 503 and hides sensitive details when ping fails."""
        mock_client.admin.command.side_effect = ConnectionFailure(
            "connection refused for mongodb://user:pass@mongo:27017/"
        )

        response = self.client.get("/ready")

        self.assertEqual(response.status_code, 503)
        body = response.get_json()
        self.assertEqual(body, {"status": "not ready", "database": "unavailable"})
        self.assertNotIn("pass", str(body))


if __name__ == "__main__":
    unittest.main()

import json
import unittest
from copy import deepcopy
from io import BytesIO, StringIO
from unittest.mock import patch
from urllib.error import HTTPError

from codebase_lessons.model_client import OpenAIClient


class ModelSchemaTests(unittest.TestCase):
    def test_default_json_schema_envelope(self):
        expected_schema = {
            "type": "object",
            "$defs": {
                "minItems": {
                    "type": "object",
                    "properties": {"minimum": {"type": "integer"}},
                    "required": ["minimum"],
                    "additionalProperties": False,
                },
            },
            "properties": {
                "minLength": {"type": "array", "items": {"type": "string"}},
                "minItems": {"type": "array", "items": {"$ref": "#/$defs/minItems"}},
            },
            "required": ["minLength", "minItems"],
            "additionalProperties": False,
        }
        schema = deepcopy(expected_schema)
        schema["$defs"]["minItems"]["properties"]["minimum"]["minimum"] = 0
        schema["$defs"]["minItems"]["properties"]["minimum"]["maximum"] = 10
        schema["properties"]["minLength"]["items"]["minLength"] = 1
        schema["properties"]["minLength"]["items"]["maxLength"] = 80
        schema["properties"]["minItems"]["minItems"] = 1
        schema["properties"]["minItems"]["maxItems"] = 3
        original_schema = deepcopy(schema)
        messages = [{"role": "user", "content": "Return a structured response."}]
        client = OpenAIClient(base_url="https://example.test/v1", model="test-model")

        with patch("codebase_lessons.model_client.build_opener") as build_opener:
            open_request = build_opener.return_value.open
            open_request.return_value = StringIO(
                '{"choices":[{"finish_reason":"stop","message":{"content":"{}"}}]}'
            )
            client.complete(messages, "test_response", schema)

        request = open_request.call_args.args[0]
        self.assertEqual(
            json.loads(request.data),
            {
                "model": "test-model",
                "messages": messages,
                "response_format": {
                    "type": "json_schema",
                    "json_schema": {"name": "test_response", "strict": True, "schema": expected_schema},
                },
            },
        )
        self.assertEqual(schema, original_schema)

    def test_surfaces_http_error_json_message(self):
        client = OpenAIClient(base_url="https://example.test/v1", model="test-model")
        body = BytesIO(b'{"error":{"message":"Unsupported parameter: response_format"}}')
        error = HTTPError("https://example.test/v1/chat/completions", 400, "Bad Request", {}, body)

        with patch("codebase_lessons.model_client.build_opener") as build_opener:
            build_opener.return_value.open.side_effect = error
            with self.assertRaisesRegex(
                ValueError,
                r"Model server returned HTTP 400 \(Bad Request\): Unsupported parameter: response_format",
            ):
                client.complete([{"role": "user", "content": "Hi"}], "test_response", {})

    def test_unrecognized_http_error_bodies_only_report_status(self):
        client = OpenAIClient("https://example.test/v1", "test-model", "test-token")
        for body in (b"proxy trace with test-token", b'{"detail":{"debug":"test-token"}}'):
            with self.subTest(body=body), patch("codebase_lessons.model_client.build_opener") as opener:
                opener.return_value.open.side_effect = HTTPError(
                    client.base_url, 429, "proxy trace with test-token", {}, BytesIO(body)
                )
                with self.assertRaises(ValueError) as caught:
                    client.complete([], "test_response", {})
                self.assertEqual(str(caught.exception), "Model server returned HTTP 429 (Too Many Requests).")

    def test_redacts_api_key_before_truncating_error_detail(self):
        client = OpenAIClient("https://example.test/v1", "test-model", "test-token")
        detail = "x" * 296 + "test-token"
        body = BytesIO(json.dumps({"error": detail}).encode())
        with patch("codebase_lessons.model_client.build_opener") as opener:
            opener.return_value.open.side_effect = HTTPError(client.base_url, 400, "", {}, body)
            with self.assertRaises(ValueError) as caught:
                client.complete([], "test_response", {})
        rendered = str(caught.exception).split(": ", 1)[1]
        self.assertTrue(rendered.startswith("x" * 296))
        self.assertLessEqual(len(rendered), 300)
        self.assertNotIn("test", rendered)

    def test_surfaces_structured_output_refusal(self):
        client = OpenAIClient("https://example.test/v1", "test-model", "test-token")

        with patch("codebase_lessons.model_client.build_opener") as build_opener:
            build_opener.return_value.open.return_value = StringIO(
                '{"choices":[{"finish_reason":"stop","message":{"content":null,"refusal":"Cannot comply. test-token"}}]}'
            )
            with self.assertRaisesRegex(ValueError, r"^Model refused the request: Cannot comply\. \[redacted\]$"):
                client.complete([{"role": "user", "content": "Hi"}], "test_response", {})

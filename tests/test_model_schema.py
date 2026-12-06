import json
import unittest
from copy import deepcopy
from io import StringIO
from unittest.mock import patch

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
        schema["properties"]["minLength"]["items"]["minLength"] = 1
        schema["properties"]["minItems"]["minItems"] = 1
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

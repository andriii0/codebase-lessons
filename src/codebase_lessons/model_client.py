"""Structured responses over the OpenAI-compatible Chat Completions API."""

import json
from dataclasses import dataclass, field
from http.client import HTTPException
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


class ChatClient(Protocol):
    model: str

    def complete(self, messages: list[dict[str, str]], name: str, schema: dict) -> str: ...


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _transport_schema(schema: dict) -> dict:
    """Keep local value constraints out of the provider's strict schema."""
    result = schema.copy()
    for key in ("minLength", "minimum", "minItems"):
        result.pop(key, None)
    for key in ("properties", "$defs"):
        if key in schema:
            result[key] = {name: _transport_schema(child) for name, child in schema[key].items()}
    for key in ("items", "additionalProperties"):
        if isinstance(schema.get(key), dict):
            result[key] = _transport_schema(schema[key])
    for key in ("anyOf", "oneOf", "allOf", "prefixItems"):
        if key in schema:
            result[key] = [_transport_schema(child) for child in schema[key]]
    return result


@dataclass
class OpenAIClient:
    base_url: str
    model: str
    api_key: str | None = field(default=None, repr=False)
    response_format: str = "json_schema"

    def complete(self, messages: list[dict[str, str]], name: str, schema: dict) -> str:
        url = urlsplit(self.base_url)
        if url.scheme not in {"https", "http"} or not url.hostname or url.username or url.query or url.fragment:
            raise ValueError("Supply an HTTP(S) API base URL without credentials, query or fragment.")
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        body = {
            "model": self.model,
            "messages": messages,
            "response_format": {"type": self.response_format},
        }
        if self.response_format == "json_schema":
            body["response_format"]["json_schema"] = {
                "name": name, "strict": True, "schema": _transport_schema(schema),
            }
        elif self.response_format != "json_object":
            raise ValueError("Expected json_schema or json_object response format.")
        request = Request(self.base_url.rstrip("/") + "/chat/completions",
                          data=json.dumps(body).encode("utf-8"), headers=headers)
        try:
            with build_opener(_NoRedirect()).open(request, timeout=180) as response:
                data = json.load(response)
        except HTTPError as exc:
            raise ValueError(f"Model server returned HTTP {exc.code} ({exc.reason}).") from exc
        except (HTTPException, URLError, OSError) as exc:
            raise ValueError(f"Could not reach the model server: {exc}") from exc
        try:
            choice = data["choices"][0]
            if choice.get("finish_reason") != "stop":
                raise ValueError(f"Model response incomplete: {choice.get('finish_reason')}")
            content = choice["message"]["content"]
        except (KeyError, IndexError, TypeError, AttributeError) as exc:
            raise ValueError("Invalid Chat Completions response.") from exc
        if not isinstance(content, str) or not content.strip():
            raise ValueError("Model returned no answer.")
        return content

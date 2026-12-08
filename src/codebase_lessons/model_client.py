"""Structured responses over the OpenAI-compatible Chat Completions API."""

import json
import time
from dataclasses import dataclass, field
from datetime import timezone
from email.utils import parsedate_to_datetime
from http.client import HTTPException, responses
from typing import Protocol
from urllib.error import HTTPError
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
    for key in ("minLength", "maxLength", "minimum", "maximum", "minItems", "maxItems"):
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


def _diagnostic(message: str, api_key: str | None) -> str:
    if api_key:
        message = message.replace(api_key, "[redacted]")
    return " ".join(message.split())[:300]


def _http_error_detail(exc: HTTPError, api_key: str | None) -> str:
    try:
        payload = json.loads(exc.read(4096))
    except (HTTPException, OSError, UnicodeDecodeError, json.JSONDecodeError):
        return ""
    if isinstance(payload, dict):
        error = payload.get("error")
        if isinstance(error, dict):
            error = error.get("message")
        for detail in (error, payload.get("message"), payload.get("detail")):
            if isinstance(detail, str) and detail.strip():
                return _diagnostic(detail, api_key)
    return ""


def _retry_delay(exc: HTTPError, backoff: int) -> float:
    value = (exc.headers.get("Retry-After") or "").strip() if exc.headers else ""
    if not value:
        return backoff
    if value.isascii() and value.isdecimal():
        seconds = float(value)
    else:
        try:
            date = parsedate_to_datetime(value)
            if date.tzinfo is None:
                date = date.replace(tzinfo=timezone.utc)
            seconds = date.timestamp() - time.time()
        except (ValueError, OverflowError, OSError):
            return backoff
    if seconds > 60:
        raise ValueError(f"Model server returned HTTP {exc.code}: Retry-After exceeds 60 seconds.") from None
    return max(backoff, seconds)


@dataclass
class OpenAIClient:
    base_url: str
    model: str
    api_key: str | None = field(default=None, repr=False)
    response_format: str = "json_schema"
    max_attempts: int = 1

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
        if self.max_attempts < 1:
            raise ValueError("Expected at least one request attempt.")
        for attempt in range(self.max_attempts):
            try:
                with build_opener(_NoRedirect()).open(request, timeout=180) as response:
                    data = json.load(response)
                break
            except HTTPError as exc:
                with exc:
                    if exc.code not in {429, 500, 502, 503, 504} or attempt + 1 == self.max_attempts:
                        detail = _http_error_detail(exc, self.api_key)
                        reason = responses.get(exc.code, "Unknown status")
                        suffix = f": {detail}" if detail else "."
                        raise ValueError(f"Model server returned HTTP {exc.code} ({reason}){suffix}") from None
                    delay = _retry_delay(exc, 2 ** attempt)
                time.sleep(delay)
            except (HTTPException, OSError) as exc:
                raise ValueError(f"Could not reach the model server: {_diagnostic(str(exc), self.api_key)}") from None
        try:
            choice = data["choices"][0]
            finish_reason = choice.get("finish_reason")
            if finish_reason != "stop":
                reason = _diagnostic(finish_reason, self.api_key) if isinstance(finish_reason, str) else "unknown"
                raise ValueError(f"Model response incomplete: {reason}")
            message = choice["message"]
            content = message.get("content")
            refusal = message.get("refusal")
        except (KeyError, IndexError, TypeError, AttributeError) as exc:
            raise ValueError("Invalid Chat Completions response.") from exc
        if isinstance(refusal, str) and refusal.strip():
            raise ValueError(f"Model refused the request: {_diagnostic(refusal, self.api_key)}")
        if not isinstance(content, str) or not content.strip():
            raise ValueError("Model returned no answer.")
        return content

"""Small, dependency-light client for the Airmox Studio inference API."""
from __future__ import annotations

import os
import time
from typing import Any
from urllib.parse import urljoin

import requests


class AirmoxError(RuntimeError):
    """Raised when Airmox returns an error or cannot be reached."""


class AirmoxClient:
    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        timeout: float = 90.0,
        retries: int = 2,
        session: requests.Session | None = None,
    ) -> None:
        self.api_key = (api_key or os.getenv("AIRMOX_API_KEY", "")).strip()
        self.base_url = (base_url or os.getenv("AIRM0X_BASE_URL", "http://127.0.0.1:8000")).rstrip("/") + "/"
        self.timeout = timeout
        self.retries = max(0, min(retries, 5))
        self.session = session or requests.Session()
        if not self.api_key:
            raise ValueError("AIRMOX_API_KEY is missing. Create a key in Airmox Studio first.")
        if not self.api_key.startswith("airmx_live_"):
            raise ValueError("The API key format is invalid. Expected an airmx_live_ key.")

    def _request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        url = urljoin(self.base_url, path.lstrip("/"))
        headers = dict(kwargs.pop("headers", {}) or {})
        headers["Authorization"] = f"Bearer {self.api_key}"
        headers.setdefault("Accept", "application/json")
        headers.setdefault("User-Agent", "airmox-python-sdk/1.0")
        last_error: Exception | None = None
        for attempt in range(self.retries + 1):
            try:
                response = self.session.request(
                    method,
                    url,
                    headers=headers,
                    timeout=self.timeout,
                    **kwargs,
                )
                try:
                    data = response.json()
                except ValueError:
                    data = {"detail": response.text[:1000]}
                if not response.ok:
                    message = data.get("detail") or data.get("message") or f"HTTP {response.status_code}"
                    raise AirmoxError(f"Airmox request failed ({response.status_code}): {message}")
                if not isinstance(data, dict):
                    raise AirmoxError("Airmox returned an unexpected response format.")
                return data
            except AirmoxError:
                raise
            except (requests.Timeout, requests.ConnectionError) as exc:
                last_error = exc
                if attempt < self.retries:
                    time.sleep(min(0.5 * (2**attempt), 3.0))
            except requests.RequestException as exc:
                raise AirmoxError(f"HTTP client error: {exc}") from exc
        raise AirmoxError(f"Could not connect to Airmox at {url}: {last_error}") from last_error

    def verify_key(self) -> dict[str, Any]:
        """Check that the key is active and return its bound model details."""
        return self._request("GET", "/v1/keys/verify")

    def list_models(self) -> list[dict[str, Any]]:
        """Return the model assigned to this API key."""
        data = self._request("GET", "/v1/models")
        return data.get("data", [])

    def chat_completion(
        self,
        prompt: str,
        *,
        model: str | None = None,
        max_tokens: int = 128,
        temperature: float = 0.8,
        top_k: int = 40,
    ) -> dict[str, Any]:
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("prompt must be a non-empty string")
        payload: dict[str, Any] = {
            "prompt": prompt,
            "max_tokens": max(1, min(int(max_tokens), 512)),
            "temperature": max(0.05, min(float(temperature), 2.0)),
            "top_k": max(1, min(int(top_k), 256)),
        }
        if model:
            payload["model"] = model
        return self._request("POST", "/v1/chat/completions", json=payload)

    def ask(self, prompt: str, **kwargs: Any) -> str:
        """Convenience wrapper returning only the assistant's generated text."""
        result = self.chat_completion(prompt, **kwargs)
        try:
            return str(result["choices"][0]["message"]["content"])
        except (KeyError, IndexError, TypeError) as exc:
            raise AirmoxError("The completion response did not include assistant text.") from exc

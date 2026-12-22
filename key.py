#!/usr/bin/env python3
"""Airmox connection helper / CLI.

IMPORTANT SECURITY DESIGN:
API keys that the Airmox server accepts are issued by the server dashboard and
stored server-side as hashes. This file intentionally does NOT mint locally
accepted keys: a random string made on a client cannot authenticate to a server
that has never issued it. Each workspace user can issue a distinct key for a
specific model in Studio -> API Keys.

Quick use:
    export AIRMOX_API_KEY='airmx_live_...'
    export AIRM0X_BASE_URL='https://your-domain.example'
    python key.py verify
    python key.py chat "اكتب لي مقدمة قصيرة"

As a module:
    from key import AirmoxConnection
    connection = AirmoxConnection.from_environment()
    connection.verify()
    print(connection.ask("مرحباً"))
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass
from typing import Any

from sdk.client import AirmoxClient, AirmoxError


@dataclass
class AirmoxConnection:
    """A small wrapper used by websites, scripts, and Telegram bots."""

    client: AirmoxClient

    @classmethod
    def from_environment(cls) -> "AirmoxConnection":
        """Build a connection from AIRMOX_API_KEY and AIRM0X_BASE_URL."""
        return cls(AirmoxClient())

    @classmethod
    def from_values(
        cls,
        api_key: str,
        base_url: str = "http://127.0.0.1:8000",
        timeout: float = 90.0,
    ) -> "AirmoxConnection":
        """Build a connection from explicit values (prefer env vars in production)."""
        return cls(AirmoxClient(api_key=api_key, base_url=base_url, timeout=timeout))

    def verify(self) -> dict[str, Any]:
        """Ask the real Airmox server to verify this key."""
        return self.client.verify_key()

    def is_connected(self) -> bool:
        """Return False on network or key errors instead of raising."""
        try:
            return bool(self.verify().get("valid"))
        except AirmoxError:
            return False

    def ask(self, text: str, **generation_options: Any) -> str:
        """Send one prompt to the model assigned to this API key."""
        return self.client.ask(text, **generation_options)

    def ask_messages(self, messages: list[dict[str, str]], **options: Any) -> dict[str, Any]:
        """Submit a chat-style message list to the model API."""
        return self.client._request(
            "POST",
            "/v1/chat/completions",
            json={"messages": messages, **options},
        )


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="key.py",
        description="Verify and use a server-issued Airmox API key.",
        epilog="Issue keys from Airmox Studio → مفاتيح API. This CLI does not create server keys locally.",
    )
    parser.add_argument("--base-url", default=os.getenv("AIRM0X_BASE_URL", "http://127.0.0.1:8000"))
    parser.add_argument("--api-key", default=os.getenv("AIRMOX_API_KEY"))
    parser.add_argument("--timeout", type=float, default=90.0)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("verify", help="Verify the API key with the server")
    sub.add_parser("models", help="List the model assigned to this key")
    chat = sub.add_parser("chat", help="Send a prompt to the assigned model")
    chat.add_argument("prompt", nargs="+", help="Prompt text")
    chat.add_argument("--max-tokens", type=int, default=128)
    chat.add_argument("--temperature", type=float, default=0.8)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        client = AirmoxClient(
            api_key=args.api_key,
            base_url=args.base_url,
            timeout=args.timeout,
        )
        if args.command == "verify":
            result = client.verify_key()
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0 if result.get("valid") else 1
        if args.command == "models":
            print(json.dumps(client.list_models(), ensure_ascii=False, indent=2))
            return 0
        if args.command == "chat":
            answer = client.ask(
                " ".join(args.prompt),
                max_tokens=args.max_tokens,
                temperature=args.temperature,
            )
            print(answer)
            return 0
        return 2
    except (AirmoxError, ValueError) as exc:
        print(f"Airmox error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

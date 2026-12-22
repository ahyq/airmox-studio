# Security Notes

## API key lifecycle

- Keys are generated with Python's `secrets` module on the server.
- Only a SHA-256 digest and a short visible prefix are stored in SQLite.
- The raw key is returned once at creation and cannot be read back.
- Keys are scoped to one owning user and one model.
- Revocation timestamps disable subsequent requests.
- Never commit plaintext API or Telegram bot tokens.

## Before production

1. Set a unique `AIRM0X_SECRET_KEY` of at least 32 random bytes.
2. Set `AIRM0X_COOKIE_SECURE=1` behind HTTPS.
3. Disable public registration or add verified email, abuse controls, rate limits, and account recovery.
4. Run behind a maintained reverse proxy with TLS, request-size limits, and security headers.
5. Use PostgreSQL and a separate worker queue for concurrent deployments.
6. Store datasets and checkpoints with strict filesystem permissions and a backup/retention policy.
7. Add per-account quotas, per-key throttling, audit logs, and alerts.
8. Run dependency and container scans before publishing an image.

## Current limitations

This starter is designed for a trusted private instance. It does not yet include CSRF tokens for every possible deployment topology, rate limiting, email verification, multi-factor authentication, a distributed job queue, or a formal penetration test. Do not expose an unmodified instance to the public internet with valuable data or credentials.

## Reporting

Do not publish a working exploit or real secret in an issue. Contact the project maintainer privately with a reproducible description and sanitized logs.

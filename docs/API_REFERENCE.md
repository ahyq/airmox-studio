# API Reference

Base URL: `http://localhost:8000`

All inference endpoints require `Authorization: Bearer airmx_live_...`.

## Verify key

`GET /v1/keys/verify`

Returns key validity, associated model ID and model status.

## List model

`GET /v1/models`

Returns only the model assigned to the presented key.

## Chat completion

`POST /v1/chat/completions`

Request body:

```json
{
  "prompt": "user: Hello\nassistant:",
  "max_tokens": 100,
  "temperature": 0.8,
  "top_k": 40
}
```

A simplified messages form is also accepted:

```json
{
  "messages": [
    {"role": "user", "content": "Hello"}
  ],
  "max_tokens": 100
}
```

The API returns an OpenAI-shaped `choices[0].message.content` field with Airmox metadata. The model itself is not a chat-tuned model by default; it continues the given byte-level text prompt.

## Workspace endpoints

Browser session required:

- `POST /auth/register`, `POST /auth/login`, `POST /auth/logout`, `GET /auth/me`
- `GET /api/dashboard`
- `GET/POST /api/models`, `DELETE /api/models/{id}`
- `GET/POST /api/datasets`, `DELETE /api/datasets/{id}`
- `POST /api/keys`, `DELETE /api/keys/{id}`
- `POST /api/training/start`, `POST /api/training/{job_id}/stop`, `GET /api/jobs/{job_id}`

Interactive OpenAPI schema: `/api-docs`.

# Production roadmap

This document separates what is implemented from the work needed for a larger public service.

## Implemented in this starter

- Session-based user registration and authentication.
- Per-user model, corpus, job, and API key ownership.
- Server-issued high-entropy API secrets, hash-at-rest, per-model scoping, and revocation.
- Real single-process PyTorch training with checkpoint/resume.
- Basic inference endpoint and Python/Telegram examples.
- Arabic responsive UI and local onboarding.

## Before a public beta

- Verify email, password reset, stronger account protection, login throttling, per-IP and per-account rate limits.
- Add CSRF protections for all state-changing routes and a strict CORS policy where cross-origin clients are needed.
- Use PostgreSQL migrations and a dedicated job queue; do not rely on in-process threads for durable training jobs.
- Separate model-serving workers from trainer workers.
- Add dataset previews, deduplication, PII filters, content policy controls, and a train/validation split.
- Add tokenization abstraction and trainable BPE/SentencePiece tokenizers.
- Add job cancellation state persistence, retry policies, worker heartbeats, and checkpoint retention.
- Add resource quotas (CPU, RAM, VRAM, storage, time) and usage accounting.
- Add structured logging, metrics, tracing, audit records, alerts, and operational dashboards.
- Add billing only after costs and quotas are measurable; never imply unlimited compute.

## Scale-out architecture

- API: FastAPI behind a TLS reverse proxy.
- Database: PostgreSQL with migrations.
- Queue: Redis-backed worker queue or equivalent durable scheduler.
- Storage: object storage for raw corpora and checkpoints.
- Trainers: dedicated workers with hardware labels and isolation.
- Training: configurable backends including PyTorch DDP/FSDP, evaluation jobs, and tokenizer training.
- Serving: independently scaled inference workers with model cache and admission control.
- Observability: metrics for tokens/sec, loss, queue age, GPU utilization, VRAM, failures, and storage.

# Architecture

## Runtime topology

- FastAPI serves server-rendered pages and JSON APIs.
- Starlette signed cookie session carries the authenticated user ID.
- SQLite stores users, model metadata, datasets metadata, jobs, and API-key hashes.
- Uploaded corpus files are isolated under `data/users/<user-id>/`.
- Training runs in a daemon thread in the single web process for this starter version.
- PyTorch owns the model and optimizer; checkpoint files are under `checkpoints/<user-id>/<model-id>/`.
- The `/v1` inference API accepts an `airmx_live_` bearer key and loads the model checkpoint for that key's model.

## Security boundary

The UI session is used for workspace administration. Machine-to-machine inference uses API keys. A key row includes `user_id` and `model_id`; the key hash is compared after hashing the provided bearer token. The client never chooses another user's model ID.

## Training semantics

The model is initialized from random weights when no compatible checkpoint exists. It is a causal decoder with token embeddings, learned positional embeddings, pre-layer-normalized self-attention blocks, MLP blocks, and a tied language-model head. The target is the next byte in a UTF-8 byte stream.

The training target is an absolute byte-token budget for the job. The loop increments by `batch_size * block_size` per optimizer step, so the last step can slightly overshoot the requested target. It saves the optimizer state and counters so a later job can resume from the same checkpoint.

## Scale-out path

A production evolution should separate the API server from training workers, store job state in Postgres, submit work through Redis/Celery or a comparable queue, store datasets/checkpoints in object storage, implement quotas and worker scheduling, and use distributed training (for example DDP/FSDP) only after benchmarking the target hardware and model family.

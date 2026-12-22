from __future__ import annotations

import json
import math
import threading
import time
from pathlib import Path
from typing import Callable

import torch

from .dataset import get_batch, load_corpus
from .model import TinyGPT, count_parameters

ProgressCallback = Callable[[int, int, int, float | None, str], None]


def choose_device(requested: str = "auto") -> str:
    if requested == "auto":
        if torch.cuda.is_available():
            return "cuda"
        if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
            return "mps"
        return "cpu"
    if requested == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA was selected but this PyTorch installation has no CUDA device.")
    return requested


def train_job(
    *,
    dataset_path: str,
    checkpoint_path: str,
    model_config: dict,
    training_config: dict,
    target_tokens: int,
    initial_tokens: int = 0,
    stop_event: threading.Event | None = None,
    progress: ProgressCallback | None = None,
    device_request: str = "auto",
) -> dict:
    """Train a GPT from random initialization or resume from its latest checkpoint."""
    stop_event = stop_event or threading.Event()
    device = choose_device(device_request)
    if device == "cuda":
        torch.backends.cuda.matmul.allow_tf32 = True

    corpus = load_corpus(dataset_path)
    block_size = int(model_config["block_size"])
    batch_size = int(training_config.get("batch_size", 8))
    learning_rate = float(training_config.get("learning_rate", 3e-4))
    checkpoint_every = int(training_config.get("checkpoint_every", 100))
    checkpoint = Path(checkpoint_path)
    checkpoint.parent.mkdir(parents=True, exist_ok=True)

    model = TinyGPT(**model_config).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=learning_rate, weight_decay=0.1)
    tokens_seen = int(initial_tokens)
    step = 0
    latest_loss: float | None = None

    if checkpoint.exists():
        saved = torch.load(checkpoint, map_location=device, weights_only=True)
        if saved.get("model_config") == model_config:
            model.load_state_dict(saved["model_state"])
            if saved.get("optimizer_state"):
                optimizer.load_state_dict(saved["optimizer_state"])
            tokens_seen = max(tokens_seen, int(saved.get("tokens_seen", 0)))
            step = int(saved.get("step", 0))
            latest_loss = saved.get("loss")

    model.train()
    started = time.monotonic()
    last_report = started
    last_checkpoint = step
    tokens_per_step = batch_size * block_size

    def save_checkpoint() -> None:
        payload = {
            "model_state": model.state_dict(),
            "optimizer_state": optimizer.state_dict(),
            "model_config": model_config,
            "tokens_seen": tokens_seen,
            "step": step,
            "loss": latest_loss,
        }
        temporary = checkpoint.with_suffix(".tmp")
        torch.save(payload, temporary)
        temporary.replace(checkpoint)
        meta = checkpoint.with_suffix(".json")
        meta.write_text(
            json.dumps(
                {
                    "tokens_seen": tokens_seen,
                    "step": step,
                    "loss": latest_loss,
                    "parameters": count_parameters(model),
                    "device": device,
                    "updated_at": time.time(),
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

    if progress:
        progress(tokens_seen, step, target_tokens, latest_loss, "running")

    while tokens_seen < target_tokens and not stop_event.is_set():
        x, y = get_batch(corpus, batch_size, block_size, device)
        _, loss = model(x, y)
        if loss is None or not torch.isfinite(loss):
            raise RuntimeError("Training loss became invalid; training was stopped.")
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()

        step += 1
        tokens_seen += tokens_per_step
        latest_loss = float(loss.detach().cpu())

        if step - last_checkpoint >= checkpoint_every:
            save_checkpoint()
            last_checkpoint = step

        now = time.monotonic()
        if progress and (now - last_report >= 1.0 or step == 1):
            progress(tokens_seen, step, target_tokens, latest_loss, "running")
            last_report = now

    save_checkpoint()
    elapsed = max(time.monotonic() - started, 1e-6)
    final_status = "stopped" if stop_event.is_set() and tokens_seen < target_tokens else "completed"
    result = {
        "status": final_status,
        "tokens_seen": tokens_seen,
        "step": step,
        "loss": latest_loss,
        "parameters": count_parameters(model),
        "device": device,
        "elapsed_seconds": round(elapsed, 2),
        "tokens_per_second": round(max(tokens_seen - initial_tokens, 0) / elapsed, 2),
    }
    if progress:
        progress(tokens_seen, step, target_tokens, latest_loss, final_status)
    return result

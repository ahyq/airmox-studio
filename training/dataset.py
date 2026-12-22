from __future__ import annotations

from pathlib import Path

import torch


SUPPORTED_EXTENSIONS = {".txt", ".md", ".csv", ".jsonl", ".log"}


def load_corpus(path: str | Path) -> torch.Tensor:
    file_path = Path(path)
    if file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported dataset extension: {file_path.suffix}")
    raw = file_path.read_bytes()
    if len(raw) < 1_000:
        raise ValueError("Dataset is too small; provide at least 1,000 bytes of text.")
    return torch.tensor(list(raw), dtype=torch.long)


def get_batch(data: torch.Tensor, batch_size: int, block_size: int, device: str):
    if len(data) <= block_size + 1:
        raise ValueError("Dataset must contain more bytes than block_size + 1.")
    ix = torch.randint(len(data) - block_size - 1, (batch_size,))
    x = torch.stack([data[i : i + block_size] for i in ix])
    y = torch.stack([data[i + 1 : i + block_size + 1] for i in ix])
    return x.to(device), y.to(device)

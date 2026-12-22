from __future__ import annotations


class ByteTokenizer:
    """UTF-8 byte tokenizer. IDs 0..255 correspond directly to individual bytes.

    This intentionally keeps the starter platform dependency-light. A byte is a
    training token here; byte counts are NOT comparable to BPE token counts from
    GPT/Llama-family tokenizers. Arabic characters commonly occupy multiple bytes.
    """

    vocab_size = 256

    def encode(self, text: str) -> list[int]:
        return list(text.encode("utf-8", errors="replace"))

    def decode(self, token_ids: list[int]) -> str:
        return bytes(int(token) % 256 for token in token_ids).decode("utf-8", errors="replace")

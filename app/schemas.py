from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator


class AuthPayload(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=10, max_length=256)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        value = value.strip().lower()
        if "@" not in value or "." not in value.rsplit("@", 1)[-1]:
            raise ValueError("البريد الإلكتروني غير صالح.")
        return value


class ModelCreate(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    description: str = Field(default="", max_length=500)
    d_model: int = Field(default=128, ge=64, le=512)
    n_layers: int = Field(default=4, ge=2, le=16)
    n_heads: int = Field(default=4, ge=2, le=16)
    block_size: int = Field(default=256, ge=64, le=1024)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        return value.strip()

    @model_validator(mode="after")
    def check_heads(self):
        if self.d_model % self.n_heads != 0:
            raise ValueError("d_model يجب أن يقبل القسمة على n_heads.")
        return self


class KeyCreate(BaseModel):
    model_id: str
    name: str = Field(min_length=2, max_length=80)
    purpose: Literal["telegram", "website", "mobile", "python", "general"] = "general"


class TrainingStart(BaseModel):
    model_id: str
    dataset_id: str
    target_tokens: int = Field(ge=1_000, le=1_000_000_000_000)
    batch_size: int = Field(default=8, ge=1, le=64)
    learning_rate: float = Field(default=0.0003, gt=0, le=0.01)
    checkpoint_every: int = Field(default=100, ge=10, le=10_000)


class ChatPayload(BaseModel):
    model: str | None = None
    prompt: str | None = None
    messages: list[dict[str, str]] | None = None
    max_tokens: int = Field(default=128, ge=1, le=512)
    temperature: float = Field(default=0.8, ge=0.05, le=2.0)
    top_k: int = Field(default=40, ge=1, le=256)

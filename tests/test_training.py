import torch

from training.dataset import get_batch
from training.model import TinyGPT, count_parameters
from training.tokenizer import ByteTokenizer


def test_byte_tokenizer_round_trip():
    tokenizer = ByteTokenizer()
    text = "أيرموكس — نموذج لغوي"
    assert tokenizer.decode(tokenizer.encode(text)) == text
    assert tokenizer.vocab_size == 256


def test_model_forward_has_expected_shapes():
    model = TinyGPT(d_model=64, n_layers=2, n_heads=4, block_size=32, dropout=0.0)
    inputs = torch.randint(0, 256, (2, 32))
    logits, loss = model(inputs, inputs)
    assert logits.shape == (2, 32, 256)
    assert loss is not None and torch.isfinite(loss)
    assert count_parameters(model) > 0


def test_batch_shapes():
    data = torch.arange(300, dtype=torch.long) % 256
    x, y = get_batch(data, batch_size=4, block_size=32, device="cpu")
    assert x.shape == y.shape == (4, 32)
    assert torch.equal(x[:, 1:], y[:, :-1])

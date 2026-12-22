from app.security import hash_api_key, hash_password, issue_api_key, verify_password


def test_password_hash_round_trip():
    encoded = hash_password("A-long-test-password-123")
    assert verify_password("A-long-test-password-123", encoded)
    assert not verify_password("wrong-password", encoded)


def test_api_keys_are_unique_and_hashable():
    first = issue_api_key()
    second = issue_api_key()
    assert first.startswith("airmx_live_")
    assert first != second
    assert hash_api_key(first) != hash_api_key(second)

from app.core.security import create_access_token, decode_access_token, hash_password, verify_password


def test_password_hash_verifies_password():
    hashed = hash_password("a-strong-test-password")
    assert hashed != "a-strong-test-password"
    assert verify_password("a-strong-test-password", hashed)
    assert not verify_password("wrong-password", hashed)


def test_access_token_contains_subject():
    token = create_access_token("admin@example.com")
    payload = decode_access_token(token)
    assert payload["sub"] == "admin@example.com"

from __future__ import annotations

from app.auth.password import hash_password, random_hex_password, verify_password


class TestHashPassword:
    def test_hash_and_verify_roundtrip(self) -> None:
        stored = hash_password("s3cret!value")
        assert stored != "s3cret!value"
        assert verify_password("s3cret!value", stored) is True

    def test_wrong_password_fails(self) -> None:
        stored = hash_password("right-pass")
        assert verify_password("wrong-pass", stored) is False

    def test_hashes_are_unique_per_salt(self) -> None:
        a = hash_password("same-password")
        b = hash_password("same-password")
        assert a != b  # random salt means distinct hashes

    def test_no_plaintext_in_stored(self) -> None:
        stored = hash_password("top-secret")
        assert "top-secret" not in stored

    def test_self_describing_format(self) -> None:
        stored = hash_password("x")
        parts = stored.split("$")
        assert len(parts) == 4
        assert parts[0] == "pbkdf2_sha256"
        assert parts[1].isdigit()

    def test_verify_rejects_malformed(self) -> None:
        assert verify_password("x", "") is False
        assert verify_password("x", "not-a-hash") is False
        assert verify_password("x", "$1$a$b") is False


class TestRandomHexPassword:
    def test_random_and_sufficient_length(self) -> None:
        password = random_hex_password()
        assert len(password) == 32  # 16 bytes -> 32 hex chars
        assert random_hex_password() != password
from app.security import hash_password, verify_password


def test_hash_password_does_not_return_plain_text() -> None:
    password = "correct horse battery staple"

    hashed_password = hash_password(password)

    assert hashed_password != password


def test_verify_password_accepts_the_correct_password() -> None:
    password = "correct horse battery staple"
    hashed_password = hash_password(password)

    assert verify_password(password, hashed_password) is True


def test_verify_password_rejects_an_incorrect_password() -> None:
    hashed_password = hash_password("correct horse battery staple")

    assert verify_password("incorrect password", hashed_password) is False

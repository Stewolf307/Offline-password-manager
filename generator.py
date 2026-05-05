import secrets
import string


DEFAULT_ALPHABET = string.ascii_letters + string.digits + "!@#$%^&*()-_=+[]{};:,.?"


def generate_password(length: int = 24) -> str:
    if length < 8:
        raise ValueError("Password length must be at least 8 characters.")

    while True:
        password = "".join(secrets.choice(DEFAULT_ALPHABET) for _ in range(length))
        if (
            any(ch.islower() for ch in password)
            and any(ch.isupper() for ch in password)
            and any(ch.isdigit() for ch in password)
            and any(ch in "!@#$%^&*()-_=+[]{};:,.?" for ch in password)
        ):
            return password


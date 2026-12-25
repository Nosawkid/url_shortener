import string
import secrets

CHARACTERS = string.ascii_letters + string.digits

def generate_random_slug(length:int = 7) -> str:
    return "".join(secrets.choice(CHARACTERS) for _ in range(length))
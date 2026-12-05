from pwdlib import PasswordHash
from config import PEPPER_SECRET


def hash_password(password:str):
    """Hashes the plain password using argon2 with pepper and
       return the hashed password to be stored in the db"""

    password_hash = PasswordHash.recommended()

    if not PEPPER_SECRET:
        raise ValueError("Pepper not set")

    password_with_pepper = password + PEPPER_SECRET
    return password_hash.hash(password_with_pepper)
    
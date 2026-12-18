"""Shared credential format for isolated fixtures and the later account module."""
from hashlib import scrypt
from secrets import compare_digest, token_bytes


def _derive(password, salt):
    if not isinstance(password,str) or not password:
        raise ValueError("Expected a nonempty password")
    return scrypt(password.encode("utf8"), salt=salt, n=2**15, r=8, p=3,
                  maxmem=64*1024*1024, dklen=32)


def hash_password(password):
    salt = token_bytes(16)
    return "scrypt-v1$" + salt.hex() + "$" + _derive(password,salt).hex()


def verify_password(password, encoded):
    try:
        algorithm, salt, digest = encoded.split("$")
        return algorithm=="scrypt-v1" and compare_digest(_derive(password,bytes.fromhex(salt)),bytes.fromhex(digest))
    except (AttributeError, ValueError):
        return False

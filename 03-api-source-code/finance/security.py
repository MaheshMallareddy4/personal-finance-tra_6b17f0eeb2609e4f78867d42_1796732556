"""Salted scrypt passwords and revocable, expiring opaque bearer tokens."""
import hashlib
import hmac
import secrets
import time

from .database import Database


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()
    return f"{salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    return hmac.compare_digest(hash_password(password, stored.split("$")[0]), stored)


class AuthService:
    def __init__(self, database: Database):
        self.database = database
        self.dummy_hash = hash_password(secrets.token_urlsafe(20))

    def login(self, username: str, password: str):
        with self.database.connect() as connection:
            user = connection.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
            valid = verify_password(password, user["password_hash"] if user else self.dummy_hash)
            if not user or not valid:
                return None
            token = secrets.token_urlsafe(32)
            now = int(time.time())
            connection.execute("DELETE FROM sessions WHERE expires_at<=?", (now,))
            connection.execute("INSERT INTO sessions VALUES(?,?,?)",
                               (self.digest(token), user["id"], now + 3600))
            return {"access_token": token, "token_type": "bearer", "expires_in": 3600}

    @staticmethod
    def digest(token):
        return hashlib.sha256(token.encode()).hexdigest()

    def user_for(self, token: str):
        with self.database.connect() as connection:
            row = connection.execute(
                "SELECT users.id,username,currency FROM users JOIN sessions ON users.id=sessions.user_id "
                "WHERE token_hash=? AND expires_at>?", (self.digest(token), int(time.time()))).fetchone()
            return dict(row) if row else None

    def logout(self, token: str):
        with self.database.connect() as connection:
            connection.execute("DELETE FROM sessions WHERE token_hash=?", (self.digest(token),))

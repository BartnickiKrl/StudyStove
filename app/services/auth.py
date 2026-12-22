import hashlib
import secrets
from datetime import timedelta
from sqlalchemy.orm import Session
from app.models.auth import AuthToken, utcnow
from app.models.user import User
from app.services import user as user_service

TOKEN_LIFETIME = timedelta(days=7)


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def authenticate_user(db: Session, login: str, password: str) -> User | None:
    """Login może być nazwą użytkownika albo adresem e-mail."""
    login = login.strip()
    user = user_service.get_user_by_username(db, login) or user_service.get_user_by_email(db, login)
    if not user or not user_service.verify_password(password, user.hashed_password):
        return None
    return user


def create_token(db: Session, user: User) -> str:
    now = utcnow()
    # Przy okazji sprzątamy wygasłe sesje tego użytkownika
    db.query(AuthToken).filter(
        AuthToken.user_id == user.id,
        AuthToken.expires_at <= now,
    ).delete(synchronize_session=False)

    token = secrets.token_urlsafe(32)
    db.add(AuthToken(
        token_hash=_hash_token(token),
        user_id=user.id,
        expires_at=now + TOKEN_LIFETIME,
    ))
    db.commit()
    return token


def get_user_by_token(db: Session, token: str) -> User | None:
    db_token = db.query(AuthToken).filter(AuthToken.token_hash == _hash_token(token)).first()
    if not db_token or db_token.expires_at <= utcnow():
        return None
    return db_token.user


def revoke_token(db: Session, token: str) -> None:
    db.query(AuthToken).filter(
        AuthToken.token_hash == _hash_token(token)
    ).delete(synchronize_session=False)
    db.commit()

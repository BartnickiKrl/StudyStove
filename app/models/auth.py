from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base


def utcnow() -> datetime:
    # Naiwny czas UTC (SQLite nie przechowuje stref czasowych)
    return datetime.now(timezone.utc).replace(tzinfo=None)


class AuthToken(Base):
    """Aktywna sesja zalogowanego użytkownika. Wylogowanie = usunięcie wiersza."""

    __tablename__ = "auth_tokens"

    id = Column(Integer, primary_key=True, index=True)
    # Trzymamy tylko skrót SHA-256 tokenu – wyciek bazy nie daje gotowych tokenów
    token_hash = Column(String(64), unique=True, index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    expires_at = Column(DateTime, nullable=False)

    # Relacje
    user = relationship("User")

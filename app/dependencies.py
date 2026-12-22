from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.services import auth as auth_service

# tokenUrl: z tego endpointu korzysta przycisk "Authorize" w Swaggerze (/docs)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    """Dodaj `current_user: User = Depends(get_current_user)` do endpointu,
    żeby był dostępny tylko dla zalogowanych."""
    user = auth_service.get_user_by_token(db, token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sesja wygasła lub jest nieprawidłowa. Zaloguj się ponownie.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def ensure_same_user(current_user: User, user_id: int) -> None:
    """Dla endpointów z user_id w ścieżce lub body: tylko własne dane."""
    if current_user.id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Brak dostępu do danych innego użytkownika.",
        )

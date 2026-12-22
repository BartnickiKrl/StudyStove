import bcrypt
from sqlalchemy.orm import Session
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate
from app.services.meal import seed_default_meals

def get_user_by_id(db: Session, user_id: int) -> User | None:
    return db.query(User).filter(User.id == user_id).first()
def get_user_by_username(db: Session, username: str) -> User | None:
    return db.query(User).filter(User.username == username).first()
def get_user_by_email(db: Session, email: str) -> User | None:
    return db.query(User).filter(User.email == email).first()

def hash_password(plain_password: str) -> str:
    password_bytes = plain_password.encode("utf-8")
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password_bytes, salt).decode("utf-8")
def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8"),
        )
    except ValueError:
        # bcrypt odrzuca hasła dłuższe niż 72 bajty – takie hasło na pewno jest błędne
        return False

def update_user(db: Session, db_user: User, user_update: UserUpdate) -> User:
    # exclude_none: wysłany null nie wyczyści obowiązkowego pola (kolumny są NOT NULL)
    # mode="json": enumy zapisują się jako zwykłe stringi
    update_data = user_update.model_dump(exclude_unset=True, exclude_none=True, mode="json")
    for key, value in update_data.items():
        setattr(db_user, key, value)
    db.commit()
    db.refresh(db_user)
    return db_user

def create_user(db: Session, user_data: UserCreate) -> User:
    # 1. Hashujemy hasło
    hashed_pw = hash_password(user_data.password)
    
    # 2. Zamieniamy schemat Pydantic na słownik (wyrzucamy surowe password)
    data_dict = user_data.model_dump(exclude={"password"})
    
    # 3. Tworzymy obiekt modelu SQLAlchemy i zapisujemy
    db_user = User(**data_dict, hashed_password=hashed_pw)
    db.add(db_user)
    db.commit()
    seed_default_meals(db, db_user.id)
    db.refresh(db_user) # Pobiera wygenerowane ID z bazy
    
    return db_user

def update_fridge(db: Session, user_id: int, items: list[str]) -> User | None:
    user = db.query(User).filter(User.id == user_id).first()
    if user:
        user.fridge_contents = items
        db.commit()
        db.refresh(user)
    return user
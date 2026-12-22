from sqlalchemy import Column, Integer, String, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from app.database import Base


class Meal(Base):
    __tablename__ = "meals"

    id = Column(Integer, primary_key=True, index=True)
    nazwa = Column(String, unique=True, index=True, nullable=False)
    kategoria = Column(String, nullable=False)

    # Flagi 0 / 1
    mieso = Column(Integer, default=0, nullable=False)
    ryba = Column(Integer, default=0, nullable=False)
    wege = Column(Integer, default=0, nullable=False)
    ostre = Column(Integer, default=0, nullable=False)

    czas_przygotowania = Column(Integer, nullable=False)
    koszt = Column(String, nullable=False)
    kalorie = Column(Integer, nullable=True)  # kcal na porcję

    # Relacje
    user_links = relationship("UserMeal", back_populates="meal", cascade="all, delete-orphan")


class UserMeal(Base):
    __tablename__ = "user_meals"
    __table_args__ = (
        UniqueConstraint("user_id", "meal_id", name="uq_user_meal"),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    meal_id = Column(Integer, ForeignKey("meals.id"), index=True, nullable=False)
    ocena = Column(Integer, nullable=True)  # ocena dania przez użytkownika 1–5, None = nieocenione

    # Relacje
    user = relationship("User", back_populates="user_meals")
    meal = relationship("Meal", back_populates="user_links")
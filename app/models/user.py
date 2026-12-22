from sqlalchemy import Column, Integer, String, Float, JSON
from sqlalchemy.orm import relationship
from app.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)

    weight = Column(Float, nullable=False)
    height = Column(Float, nullable=False)
    age = Column(Integer, nullable=False)
    gender = Column(String, nullable=False)
    budget = Column(Float, nullable=False)
    workouts_per_week = Column(Integer, nullable=False)
    workout_commute = Column(Integer, nullable=False, default=0, server_default="0")  # dojazd na trening w jedną stronę, min
    workout_duration = Column(Integer, nullable=False, default=60, server_default="60")  # sam trening, min
    training_goal = Column(String, nullable=False)
    diet_type = Column(String, nullable=False)

    # Listy
    allergies = Column(JSON, default=list)
    kitchen_equipment = Column(JSON, default=list)
    preferences = Column(JSON, default=list)
    fridge_contents = Column(JSON, default=list)

    # Relacje (klucz obcy do planów i posiłków)
    plans = relationship("Plan", back_populates="user", cascade="all, delete-orphan")
    user_meals = relationship("UserMeal", back_populates="user", cascade="all, delete-orphan")
from sqlalchemy import Column, Integer, String, Float, Time, Text, JSON, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base

class Plan(Base):
    __tablename__ = "plans"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)

    # Relacje
    user = relationship("User", back_populates="plans")
    time_slots = relationship("TimeSlot", back_populates="plan", cascade="all, delete-orphan")

class TimeSlot(Base):
    __tablename__ = "time_slots"

    id = Column(Integer, primary_key=True, index=True)
    plan_id = Column(Integer, ForeignKey("plans.id"), index=True, nullable=False)
    day_of_week = Column(String(3), nullable=False)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    activity_type = Column(String, nullable=False)
    meal_id = Column(Integer, ForeignKey("meals.id"), index=True)

    recipe = Column(Text, nullable=True)
    shopping_list = Column(JSON, nullable=True)

    # Relacje
    plan = relationship("Plan", back_populates="time_slots")
    meal = relationship("Meal")
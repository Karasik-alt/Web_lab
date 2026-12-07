from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    hashed_password = Column(String)

    cages = relationship("Cage", back_populates="owner")


class Cage(Base):
    __tablename__ = "cages"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)  # ИНДЕКС для быстрого поиска по имени
    capacity = Column(Integer, default=1)  # Сколько хомяков влезает
    owner_id = Column(Integer, ForeignKey("users.id"),
                      index=True)  # ИНДЕКС для ForeignKey

    owner = relationship("User", back_populates="cages")
    hamsters = relationship("Hamster", back_populates="cage")


class Hamster(Base):
    __tablename__ = "hamsters"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    weight = Column(Integer)
    owner_id = Column(Integer, ForeignKey("users.id"), index=True)
    cage_id = Column(Integer, ForeignKey("cages.id"), index=True)  # ИНДЕКС

    cage = relationship("Cage", back_populates="hamsters")

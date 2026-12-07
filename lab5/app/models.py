from sqlalchemy import Column, Integer, String
from app.database import Base


class Hamster(Base):
    __tablename__ = "hamsters"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    weight = Column(Integer)

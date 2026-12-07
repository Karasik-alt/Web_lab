import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# Конфигурация через переменные окружения
DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql+psycopg://hamster:hamster@localhost:5432/hamsters")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

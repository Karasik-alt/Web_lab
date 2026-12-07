import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app, get_db
from app.database import Base

# Настройка тестовой БД (SQLite в памяти)
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(
    autocommit=False, autoflush=False, bind=engine)
Base.metadata.create_all(bind=engine)

# Подменяем реальную БД на тестовую (Dependency Override)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)

# Тесты


def test_create_hamster_success():
    response = client.post("/hamsters", json={"name": "Тестик", "weight": 50})
    assert response.status_code == 201
    assert response.json()["name"] == "Тестик"
    assert response.json()["id"] == 1


def test_create_hamster_duplicate_name():
    # Пытаемся добавить хомячка с таким же именем
    response = client.post("/hamsters", json={"name": "Тестик", "weight": 60})
    assert response.status_code == 400
    assert response.json()["detail"] == "Хомячок с таким именем уже существует"


def test_create_hamster_invalid_weight():
    # Вес меньше 11 (ошибочный сценарий)
    response = client.post("/hamsters", json={"name": "Малыш", "weight": 5})
    assert response.status_code == 422  # Ошибка валидации Pydantic


def test_get_hamsters():
    response = client.get("/hamsters")
    assert response.status_code == 200
    assert len(response.json()) > 0


def test_delete_hamster_success():
    response = client.delete("/hamsters/1")
    assert response.status_code == 204


def test_delete_hamster_not_found():
    # Пытаемся удалить того, кого нет
    response = client.delete("/hamsters/999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Хомячок не найден"

import pytest
from unittest.mock import MagicMock
from app.repository import HamsterService, HamsterAlreadyExists, HamsterNotFound
from app.models import Hamster
from app.schemas import HamsterBase


def test_service_create_hamster_success():
    # Создаем фейковый репозиторий (Mock)
    mock_repo = MagicMock()
    mock_repo.get_by_name.return_value = None  # Имя свободно
    mock_repo.create.return_value = Hamster(id=1, name="Хома", weight=100)

    service = HamsterService(mock_repo)
    data = HamsterBase(name="Хома", weight=100)

    result = service.create(data)

    assert result.id == 1
    mock_repo.get_by_name.assert_called_once_with("Хома")
    mock_repo.create.assert_called_once()


def test_service_create_hamster_duplicate():
    mock_repo = MagicMock()
    # Имитируем, что хомячок с таким именем уже есть в БД
    mock_repo.get_by_name.return_value = Hamster(id=1, name="Хома", weight=100)

    service = HamsterService(mock_repo)
    data = HamsterBase(name="Хома", weight=100)

    with pytest.raises(HamsterAlreadyExists):
        service.create(data)

    mock_repo.create.assert_not_called()  # Проверяем, что создавать не стали


def test_service_delete_hamster_not_found():
    mock_repo = MagicMock()
    mock_repo.get_by_id.return_value = None  # Хомячка нет

    service = HamsterService(mock_repo)

    with pytest.raises(HamsterNotFound):
        service.delete(999)

from sqlalchemy.orm import Session
from app.models import Hamster
from app.schemas import HamsterBase


class HamsterAlreadyExists(Exception):
    pass


class HamsterNotFound(Exception):
    pass

# --- Слой Repository (работа с БД) ---


class HamsterRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_all(self):
        return self.db.query(Hamster).all()

    def get_by_id(self, hamster_id: int):
        return self.db.query(Hamster).filter(Hamster.id == hamster_id).first()

    def get_by_name(self, name: str):
        return self.db.query(Hamster).filter(Hamster.name == name).first()

    def create(self, hamster: Hamster):
        self.db.add(hamster)
        self.db.commit()
        self.db.refresh(hamster)
        return hamster

    def delete(self, hamster: Hamster):
        self.db.delete(hamster)
        self.db.commit()

# --- Слой Service  ---


class HamsterService:
    def __init__(self, repo: HamsterRepository):
        self.repo = repo

    def get_all(self):
        return self.repo.get_all()

    def create(self, data: HamsterBase):
        if self.repo.get_by_name(data.name):
            raise HamsterAlreadyExists()
        hamster = Hamster(name=data.name, weight=data.weight)
        return self.repo.create(hamster)

    def delete(self, hamster_id: int):
        hamster = self.repo.get_by_id(hamster_id)
        if not hamster:
            raise HamsterNotFound()
        self.repo.delete(hamster)

from sqlalchemy.orm import Session
from app.models import Hamster, User
from app.schemas import HamsterBase


class HamsterAlreadyExists(Exception):
    pass


class HamsterNotFound(Exception):
    pass


class UserAlreadyExists(Exception):
    pass


class UserRepository:
    def __init__(self, db: Session): self.db = db

    def get_by_username(self, username: str):
        return self.db.query(User).filter(User.username == username).first()

    def create(self, user: User):
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user


class HamsterRepository:
    def __init__(self, db: Session): self.db = db

    def get_all(self, owner_id: int):
        return self.db.query(Hamster).filter(Hamster.owner_id == owner_id).all()

    def get_by_name(self, name: str, owner_id: int):
        return self.db.query(Hamster).filter(Hamster.name == name, Hamster.owner_id == owner_id).first()

    def create(self, hamster: Hamster):
        self.db.add(hamster)
        self.db.commit()
        self.db.refresh(hamster)
        return hamster

    def delete(self, hamster: Hamster):
        self.db.delete(hamster)
        self.db.commit()


class HamsterService:
    def __init__(self, repo: HamsterRepository): self.repo = repo
    def get_all(self, owner_id: int): return self.repo.get_all(owner_id)

    def create(self, data: HamsterBase, owner_id: int):
        if self.repo.get_by_name(data.name, owner_id):
            raise HamsterAlreadyExists()
        hamster = Hamster(name=data.name, weight=data.weight,
                          owner_id=owner_id)
        return self.repo.create(hamster)

    def delete(self, hamster_id: int, owner_id: int):
        # Удалять можно только своих
        hamster = next((h for h in self.repo.get_all(
            owner_id) if h.id == hamster_id), None)
        if not hamster:
            raise HamsterNotFound()
        self.repo.delete(hamster)

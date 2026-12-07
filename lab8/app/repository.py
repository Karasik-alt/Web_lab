from sqlalchemy.orm import Session, selectinload
from app.models import Hamster, User, Cage
from app.schemas import HamsterBase, CageCreate


class HamsterAlreadyExists(Exception):
    pass


class HamsterNotFound(Exception):
    pass


class CageNotFound(Exception):
    pass


class CageIsFull(Exception):
    pass


class UserRepository:
    def __init__(self, db: Session): self.db = db

    def get_by_username(self, username: str): return self.db.query(
        User).filter(User.username == username).first()

    def create(self, user: User):
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user


class CageRepository:
    def __init__(self, db: Session): self.db = db

    def create(self, data: CageCreate, owner_id: int):
        cage = Cage(name=data.name, capacity=data.capacity, owner_id=owner_id)
        self.db.add(cage)
        self.db.commit()
        self.db.refresh(cage)
        return cage

    # ОПТИМИЗАЦИЯ N+1: selectinload делает 2 запроса вместо N+1
    def get_all_with_hamsters(self, owner_id: int):
        return self.db.query(Cage).options(selectinload(Cage.hamsters)).filter(Cage.owner_id == owner_id).all()


class HamsterRepository:
    def __init__(self, db: Session): self.db = db

    def get_all(self, owner_id: int): return self.db.query(
        Hamster).filter(Hamster.owner_id == owner_id).all()

    def get_by_name(self, name: str, owner_id: int): return self.db.query(
        Hamster).filter(Hamster.name == name, Hamster.owner_id == owner_id).first()

    def create(self, hamster: Hamster):
        self.db.add(hamster)
        self.db.commit()
        self.db.refresh(hamster)
        return hamster

    def delete(self, hamster: Hamster):
        self.db.delete(hamster)
        self.db.commit()


class HamsterService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = HamsterRepository(db)
        self.cage_repo = CageRepository(db)

    def get_all(self, owner_id: int): return self.repo.get_all(owner_id)

    def create(self, data: HamsterBase, owner_id: int):
        if self.repo.get_by_name(data.name, owner_id):
            raise HamsterAlreadyExists()
        hamster = Hamster(name=data.name, weight=data.weight,
                          owner_id=owner_id)
        return self.repo.create(hamster)

    def delete(self, hamster_id: int, owner_id: int):
        hamster = next((h for h in self.repo.get_all(
            owner_id) if h.id == hamster_id), None)
        if not hamster:
            raise HamsterNotFound()
        self.repo.delete(hamster)

    # ТРАНЗАКЦИЯ И КОНКУРЕНТНОСТЬ
    def move_to_cage(self, hamster_id: int, cage_id: int, owner_id: int):
        # Блокируем строку клетки (with_for_update), чтобы никто другой не мог её изменить, пока мы работаем
        cage = self.db.query(Cage).filter(
            Cage.id == cage_id, Cage.owner_id == owner_id).with_for_update().first()
        if not cage:
            raise CageNotFound()

        hamster = next((h for h in self.repo.get_all(
            owner_id) if h.id == hamster_id), None)
        if not hamster:
            raise HamsterNotFound()

        # Считаем текущее количество хомяков в клетке
        current_count = self.db.query(Hamster).filter(
            Hamster.cage_id == cage.id).count()
        if current_count >= cage.capacity:
            # Транзакция откатится (rollback), так как мы выкидываем ошибку
            raise CageIsFull()

        # Изменяем и коммитим
        hamster.cage_id = cage.id
        self.db.commit()
        return hamster

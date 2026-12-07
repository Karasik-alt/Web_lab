from pydantic import BaseModel, Field
from typing import List, Optional


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3)
    password: str = Field(..., min_length=4)


class UserResponse(BaseModel):
    id: int
    username: str

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str


class HamsterBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=20)
    weight: int = Field(..., gt=10, lt=1000)


class HamsterResponse(HamsterBase):
    id: int
    owner_id: int
    cage_id: Optional[int] = None

    class Config:
        from_attributes = True


class CageCreate(BaseModel):
    name: str = Field(..., min_length=2)
    capacity: int = Field(default=1, ge=1, le=10)


class CageResponse(BaseModel):
    id: int
    name: str
    capacity: int
    owner_id: int
    hamsters: List[HamsterResponse] = []  # Вложенный список хомяков (для N+1)

    class Config:
        from_attributes = True

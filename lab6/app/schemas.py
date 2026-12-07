from pydantic import BaseModel, Field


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

    class Config:
        from_attributes = True

from pydantic import BaseModel, Field


class HamsterBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=20)
    weight: int = Field(..., gt=10, lt=1000)


class HamsterResponse(HamsterBase):
    id: int

    class Config:
        from_attributes = True

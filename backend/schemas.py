from pydantic import BaseModel
from typing import Optional

class UserCreate(BaseModel):
    username: str
    email: str
    password: str

class UserLogin(BaseModel):
    username: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str
    user_id: int
    username: str

class MediaOut(BaseModel):
    id: int
    user_id: int
    file_path: str
    media_type: str
    created_at: str

    class Config:
        orm_mode = True
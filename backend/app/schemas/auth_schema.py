from pydantic import BaseModel, EmailStr
from typing import Literal

class RegisterRequest(BaseModel):

    name:str
    email:EmailStr
    password: str
    role:Literal["candidate","recruiter"]
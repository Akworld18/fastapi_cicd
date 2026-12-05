from pydantic import BaseModel
from pydantic import ConfigDict
from typing import List
from datetime import date

class UserBase(BaseModel):
    username:str
    email:str

class UserCreate(UserBase):
    pass

class UserResponse(UserBase):
    id:int

    model_config = ConfigDict(from_attributes=True)

class ManagerBase(BaseModel):
    user: UserResponse
    joining_date: date
    model_config = ConfigDict(from_attributes=True)
    
class EmployeeResponse(BaseModel):
    id: int
    user: UserResponse
    joining_date: date
    active: bool
    manager: ManagerBase | None = None
    model_config = ConfigDict(from_attributes=True)

class EmployeeCreate(BaseModel):
    user_id: int
    joining_date: date
    manager_id: int | None = None

class EmployeeUpdate(BaseModel):
    joining_date: date | None = None
    active: bool | None = None
    manager_id: int | None = None


    
    

from datetime import date
from pydantic import BaseModel, ConfigDict


class OnboardCreate(BaseModel):
    onboarding_date: date
    status: bool = False


class OnboardResponse(OnboardCreate):
    id: int
    employee_id: int
    model_config = ConfigDict(from_attributes=True)

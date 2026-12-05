from datetime import date, time
from pydantic import BaseModel, ConfigDict, model_validator


class AttendanceCreate(BaseModel):
    date_of_attendance: date
    check_in: time
    check_out: time

    @model_validator(mode="after")
    def validate_times(self):
        if self.check_out <= self.check_in:
            raise ValueError("check_out must be after check_in")
        return self


class AttendanceResponse(AttendanceCreate):
    id: int
    employee_id: int
    model_config = ConfigDict(from_attributes=True)

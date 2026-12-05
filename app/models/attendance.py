from datetime import date
from datetime import time

from app.database import Base
from sqlalchemy import Date, ForeignKey, Integer, Time
from sqlalchemy.orm import Mapped, mapped_column, relationship

class Attendance(Base):
    __tablename__ = "attendance"
    id:Mapped[int] = mapped_column(Integer,primary_key = True,autoincrement = True)
    employee_id:Mapped[int] = mapped_column(ForeignKey("employees.id"),nullable = False)
    date_of_attendance:Mapped[date] = mapped_column(Date,nullable = False)
    check_in:Mapped[time] = mapped_column(Time,nullable = False)
    check_out:Mapped[time] = mapped_column(Time,nullable = False)

    employee:Mapped["Employee"] = relationship("Employee",back_populates ="attendance")
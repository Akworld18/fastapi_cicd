from sqlalchemy import Column,Integer,String,ForeignKey,Boolean,Date
from sqlalchemy.orm import Mapped,mapped_column,relationship
from app.database import Base
from datetime import date

class Onboard(Base):
    __tablename__ = "onboard"
    id:Mapped[int] = mapped_column(Integer,primary_key = True, autoincrement = True)
    employee_id:Mapped[int] = mapped_column(ForeignKey("employees.id"),nullable = False)
    onboarding_date:Mapped[date] = mapped_column(Date,nullable = False)
    status:Mapped[bool] = mapped_column(Boolean,default = False,nullable = False)

    employee:Mapped["Employee"] = relationship("Employee",back_populates = "onboard")
    
    
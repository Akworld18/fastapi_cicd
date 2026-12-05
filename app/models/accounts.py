from sqlalchemy import Column,Integer,String,ForeignKey,Boolean,Date
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base
from datetime import date
from sqlalchemy.orm import relationship

class User(Base):
    __tablename__ = "users"
    id:Mapped[int] = mapped_column(Integer,primary_key = True,autoincrement = True)
    username:Mapped[str] = mapped_column(String(50),unique = True)
    email:Mapped[str] = mapped_column(String(100),unique=True)

class Employee(Base):
    __tablename__ = "employees"
    id:Mapped[int] = mapped_column(Integer,primary_key = True,autoincrement = True)
    user_id:Mapped[int] = mapped_column(ForeignKey("users.id"),nullable = False,)
    active:Mapped[bool] = mapped_column(Boolean,nullable = False,default = True)
    joining_date:Mapped[date] = mapped_column(Date,nullable = False)
    manager_id:Mapped[int] = mapped_column(ForeignKey("employees.id"),nullable = True)
    user:Mapped["User"] = relationship("User")

    manager:Mapped["Employee"] = relationship("Employee",remote_side=[id],back_populates="subordinates")
    subordinates:Mapped[list["Employee"]] = relationship("Employee",back_populates="manager")
    

    attendance:Mapped[list["Attendance"]] = relationship("Attendance",back_populates="employee")
    onboard:Mapped[list["Onboard"]] = relationship("Onboard",back_populates="employee")
    
    
    
    
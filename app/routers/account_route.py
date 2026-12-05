from fastapi import APIRouter, Depends,HTTPException,Query
from app.schema.accounts import UserResponse, UserCreate, EmployeeCreate, ManagerBase, EmployeeResponse
from app.models.accounts import User, Employee
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from sqlalchemy import select
from sqlalchemy.orm import joinedload


router = APIRouter(prefix = "/accounts",tags=["accounts"])

@router.post("/user",response_model = UserResponse,status_code = 201)
async def create_user(user:UserCreate,db = Depends(get_db)):
    existing_user = await db.execute(select(User).where((User.email == user.email)| (User.username == user.username)))
    if existing_user.scalar_one_or_none():
        raise HTTPException(status_code = 400, detail = "User with this email or username already exists")
    new_user = User(**user.dict())
    try:
        db.add(new_user)
        await db.commit()
        await db.refresh(new_user)
        return new_user
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code = 500, detail = f"Internal Server Error{e}")

@router.get("/users",response_model = list[UserResponse])
async def get_users(db = Depends(get_db),page_size:int = Query(10,ge=1),page:int = Query(1,ge=1)):
    offset = (page - 1) * page_size
    result = await db.execute(select(User).offset(offset).limit(page_size))
    users = result.scalars().all()
    if not users:
        raise HTTPException(status_code = 404, detail = "No users found")
    
    return users

@router.post("/employee",response_model = EmployeeResponse)
async def create_employee(employee:EmployeeCreate,db:AsyncSession = Depends(get_db)):
    existing_employee = await db.execute(select(Employee).where(Employee.user_id == employee.user_id))
    if existing_employee.scalar_one_or_none():
        raise HTTPException(status_code = 400, detail = "Employee with this user ID already exists")
    new_employee = Employee(**employee.dict())
    try:
        db.add(new_employee)
        await db.commit()
        await db.refresh(new_employee,attribute_names=["user","manager"])
        return new_employee
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code = 500, detail = f"Internal Server Error{e}")

@router.get("/employees",response_model = list[EmployeeResponse])
async def get_employees(db:AsyncSession = Depends(get_db),page_size:int = Query(10,ge=1),page:int = Query(1,ge =1)):
    offset = (page - 1) * page_size
    result = await db.execute(select(Employee).options(joinedload(Employee.user)).offset(offset).limit(page_size))
    employees = result.scalars().all()
    if not employees:
        raise HTTPException(status_code = 404, detail = "No employees found")
    return employees

@router.get("/employee/{employee_id}",response_model = EmployeeResponse)
async def get_employee(employee_id:int,db:AsyncSession = Depends(get_db)):
    result = await db.execute(select(Employee).options(joinedload(Employee.user)).where(Employee.id == employee_id))
    employee = result.scalar_one_or_none()
    if employee is None:
        raise HTTPException(status_code = 404, detail = "Employee not found")
    return employee


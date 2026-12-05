from fastapi import APIRouter, Depends,HTTPException,Query
from app.schema.accounts import UserResponse, UserCreate, EmployeeCreate, EmployeeUpdate, EmployeeResponse
from app.schema.attendance import AttendanceCreate, AttendanceResponse
from app.schema.onboard import OnboardCreate, OnboardResponse
from app.models.accounts import User, Employee
from app.models.attendance import Attendance
from app.models.onboard import Onboard
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from sqlalchemy import select
from sqlalchemy.orm import joinedload


router = APIRouter(prefix = "/accounts",tags=["accounts"])

@router.post("/user",response_model = UserResponse,status_code = 201)
async def create_user(user:UserCreate,db = Depends(get_db)):
    existing_user = await db.execute(select(User).where((User.email == user.email)| (User.username == user.username)))
    if existing_user.scalars().first():
        raise HTTPException(status_code = 400, detail = "User with this email or username already exists")
    new_user = User(**user.model_dump())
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

employee_options = (joinedload(Employee.user), joinedload(Employee.manager).joinedload(Employee.user))


async def find_employee(db: AsyncSession, employee_id: int):
    result = await db.execute(select(Employee).options(*employee_options).where(Employee.id == employee_id))
    employee = result.scalar_one_or_none()
    if employee is None:
        raise HTTPException(status_code=404, detail="Employee not found")
    return employee


async def validate_manager(db: AsyncSession, manager_id: int | None, employee_id: int | None = None):
    seen = set()
    while manager_id is not None:
        if manager_id == employee_id or manager_id in seen:
            raise HTTPException(status_code=400, detail="Invalid manager hierarchy")
        seen.add(manager_id)
        manager = await db.get(Employee, manager_id)
        if manager is None:
            raise HTTPException(status_code=404, detail="Manager not found")
        manager_id = manager.manager_id


@router.post("/employee",response_model = EmployeeResponse, status_code=201)
async def create_employee(employee:EmployeeCreate,db:AsyncSession = Depends(get_db)):
    existing_employee = await db.execute(select(Employee).where(Employee.user_id == employee.user_id))
    if existing_employee.scalar_one_or_none():
        raise HTTPException(status_code = 400, detail = "Employee with this user ID already exists")
    if await db.get(User, employee.user_id) is None:
        raise HTTPException(status_code=404, detail="User not found")
    await validate_manager(db, employee.manager_id)
    new_employee = Employee(**employee.model_dump())
    db.add(new_employee)
    await db.commit()
    return await find_employee(db, new_employee.id)

@router.get("/employees",response_model = list[EmployeeResponse])
async def get_employees(db:AsyncSession = Depends(get_db),page_size:int = Query(10,ge=1),page:int = Query(1,ge =1)):
    offset = (page - 1) * page_size
    result = await db.execute(select(Employee).options(*employee_options).order_by(Employee.id).offset(offset).limit(page_size))
    employees = result.scalars().all()
    return employees

@router.get("/employee/{employee_id}",response_model = EmployeeResponse)
async def get_employee(employee_id:int,db:AsyncSession = Depends(get_db)):
    return await find_employee(db, employee_id)


@router.patch("/employee/{employee_id}", response_model=EmployeeResponse)
async def update_employee(employee_id: int, changes: EmployeeUpdate, db: AsyncSession = Depends(get_db)):
    employee = await find_employee(db, employee_id)
    values = changes.model_dump(exclude_unset=True)
    if any(values.get(field, True) is None for field in ("joining_date", "active")):
        raise HTTPException(status_code=422, detail="joining_date and active cannot be null")
    if "manager_id" in values:
        await validate_manager(db, values["manager_id"], employee_id)
    for field, value in values.items():
        setattr(employee, field, value)
    await db.commit()
    result = await db.execute(select(Employee).options(*employee_options).where(Employee.id == employee_id).execution_options(populate_existing=True))
    return result.scalar_one()


@router.delete("/employee/{employee_id}", status_code=204)
async def delete_employee(employee_id: int, db: AsyncSession = Depends(get_db)):
    employee = await find_employee(db, employee_id)
    for model, column in ((Employee, Employee.manager_id), (Attendance, Attendance.employee_id), (Onboard, Onboard.employee_id)):
        if (await db.execute(select(model.id).where(column == employee_id).limit(1))).first():
            raise HTTPException(status_code=409, detail="Employee has related records")
    await db.delete(employee)
    await db.commit()


@router.post("/employee/{employee_id}/onboarding", response_model=OnboardResponse, status_code=201)
async def create_onboarding(employee_id: int, data: OnboardCreate, db: AsyncSession = Depends(get_db)):
    await find_employee(db, employee_id)
    record = Onboard(employee_id=employee_id, **data.model_dump())
    db.add(record)
    await db.commit()
    await db.refresh(record)
    return record


@router.get("/employee/{employee_id}/onboarding", response_model=list[OnboardResponse])
async def list_onboarding(employee_id: int, db: AsyncSession = Depends(get_db)):
    await find_employee(db, employee_id)
    return (await db.execute(select(Onboard).where(Onboard.employee_id == employee_id).order_by(Onboard.id))).scalars().all()


@router.post("/employee/{employee_id}/attendance", response_model=AttendanceResponse, status_code=201)
async def create_attendance(employee_id: int, data: AttendanceCreate, db: AsyncSession = Depends(get_db)):
    await find_employee(db, employee_id)
    record = Attendance(employee_id=employee_id, **data.model_dump())
    db.add(record)
    await db.commit()
    await db.refresh(record)
    return record


@router.get("/employee/{employee_id}/attendance", response_model=list[AttendanceResponse])
async def list_attendance(employee_id: int, db: AsyncSession = Depends(get_db)):
    await find_employee(db, employee_id)
    return (await db.execute(select(Attendance).where(Attendance.employee_id == employee_id).order_by(Attendance.id))).scalars().all()


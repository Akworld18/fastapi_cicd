from fastapi import FastAPI
from app.routers import account_route
from app.models import accounts, attendance, onboard
app = FastAPI()

app.include_router(account_route.router)

@app.get("/health")
def health():
    return {"status": "ok"}
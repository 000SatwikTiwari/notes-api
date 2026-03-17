from fastapi import FastAPI
from app.routes import auth_routes, notes_routes

app = FastAPI(title="Notes API", description="A completely refactored, production-ready Notes API")

@app.get("/")
def home():
    return {"msg": "API running"}

# Include routers
app.include_router(auth_routes.router, tags=["Authentication"])
app.include_router(notes_routes.router, tags=["Notes"])

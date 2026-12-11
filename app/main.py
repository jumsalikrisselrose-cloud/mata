
import os
import uvicorn

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from app.database.connection import init_db, BASE_DIR

from app.routes.api_routes import (
    auth_router,
    dashboard_router,
    expense_router,
    product_router,
    sale_router,
)

# INITIALIZE DATABASE
init_db()

# CREATE FASTAPI APPLICATION
app = FastAPI(
    title="SellTrack API",
    description="Sales and Income Tracking Backend for Small Online Sellers",
    version="1.0.0",
)

# STATIC FILES CONFIGURATION
STATIC_DIR = BASE_DIR / "static"
STATIC_DIR.mkdir(parents=True, exist_ok=True)

app.mount(
    "/static",
    StaticFiles(directory=str(STATIC_DIR)),
    name="static",
)

# CORS CONFIGURATION
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API ROUTERS
app.include_router(auth_router, prefix="/api/v1")
app.include_router(dashboard_router, prefix="/api/v1")
app.include_router(product_router, prefix="/api/v1")
app.include_router(sale_router, prefix="/api/v1")
app.include_router(expense_router, prefix="/api/v1")


# ROOT ENDPOINT
@app.get("/", tags=["Root"])
def root():
    return {
        "message": "SellTrack Backend is running successfully!"
    }


# RUN SERVER
if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
    )

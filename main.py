import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from app.database.connection import init_db
from app.routes.api_routes import (
    auth_router,
    dashboard_router,
    expense_router,
    product_router,
    sale_router,
)

# Awtomatikong gagawa ng database tables sa Supabase Postgres
init_db()

app = FastAPI(
    title="SellTrack API",
    description="Sales and Income Tracking Backend for Small Online Sellers",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router, prefix="/api/v1")
app.include_router(dashboard_router, prefix="/api/v1")
app.include_router(product_router, prefix="/api/v1")
app.include_router(sale_router, prefix="/api/v1")
app.include_router(expense_router, prefix="/api/v1")


@app.get("/", tags=["Root"])
def root():
    return {"message": "SellTrack Backend is running successfully!"}


if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
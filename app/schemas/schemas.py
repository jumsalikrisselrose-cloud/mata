
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


# --- AUTH ---

class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6)


class UserLogin(BaseModel):
    username: str
    password: str


class UserOut(BaseModel):
    id: int
    username: str
    created_at: datetime


# --- PRODUCTS ---

class ProductCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    price: float = Field(..., ge=0)
    stock: int = Field(..., ge=0)


class ProductUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=120)
    price: Optional[float] = Field(None, ge=0)
    stock: Optional[int] = Field(None, ge=0)


class ProductOut(BaseModel):
    id: int
    name: str
    price: float
    stock: int
    image_path: Optional[str] = None
    created_at: datetime


# --- SALES ---

class SaleCreate(BaseModel):
    product_id: int
    quantity: int = Field(..., gt=0)


class SaleUpdate(BaseModel):
    quantity: int = Field(..., gt=0)


class SaleOut(BaseModel):
    id: int
    product_id: Optional[int]
    product_name: Optional[str] = None
    quantity: int
    unit_price: float
    total_amount: float
    created_at: datetime


# --- EXPENSES ---

class ExpenseCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=150)
    amount: float = Field(..., gt=0)


class ExpenseUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=150)
    amount: Optional[float] = Field(None, gt=0)


class ExpenseOut(BaseModel):
    id: int
    title: str
    amount: float
    created_at: datetime


# --- DASHBOARD & SUMMARIES ---

class PeriodSummary(BaseModel):
    period: str
    total_sales: float
    total_expenses: float
    estimated_income: float


class DashboardSummary(BaseModel):
    total_sales: float
    total_expenses: float
    estimated_income: float
    daily: PeriodSummary
    weekly: PeriodSummary
    monthly: PeriodSummary

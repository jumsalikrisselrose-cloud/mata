
from pathlib import Path
from typing import Optional
from uuid import uuid4

from fastapi import (
    APIRouter,
    Depends,
    Query,
    UploadFile,
    File,
    Form,
    HTTPException,
    status,
)

from app.database.connection import get_db, BASE_DIR

from app.schemas.schemas import (
    DashboardSummary,
    ExpenseCreate,
    ExpenseOut,
    ExpenseUpdate,
    ProductCreate,
    ProductOut,
    ProductUpdate,
    SaleCreate,
    SaleOut,
    SaleUpdate,
    UserCreate,
    UserLogin,
    UserOut,
)

from app.controllers import (
    auth_controller,
    dashboard_controller,
    expense_controller,
    product_controller,
    sale_controller,
)


auth_router = APIRouter(tags=["Auth"])
dashboard_router = APIRouter(tags=["Dashboard"])
product_router = APIRouter(tags=["Products"])
sale_router = APIRouter(tags=["Sales"])
expense_router = APIRouter(tags=["Expenses"])


# ==========================================
# PRODUCT IMAGE CONFIGURATION
# ==========================================

UPLOAD_DIR = BASE_DIR / "static" / "uploads" / "products"

MAX_IMAGE_SIZE = 5 * 1024 * 1024

ALLOWED_IMAGE_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}


# ==========================================
# AUTH
# ==========================================

@auth_router.post("/auth/register", response_model=UserOut)
def register(user: UserCreate, db=Depends(get_db)):
    return auth_controller.register_user(db, user)


@auth_router.post("/auth/login")
def login(credentials: UserLogin, db=Depends(get_db)):
    return auth_controller.login_user(db, credentials)


# ==========================================
# DASHBOARD
# ==========================================

@dashboard_router.get("/dashboard", response_model=DashboardSummary)
def dashboard(db=Depends(get_db)):
    return dashboard_controller.get_dashboard_summary(db)


# ==========================================
# PRODUCTS
# ==========================================

# EXISTING JSON PRODUCT ENDPOINT
@product_router.post("/products", response_model=ProductOut)
def add_product(product: ProductCreate, db=Depends(get_db)):
    return product_controller.create_product(db, product)


# NEW PRODUCT IMAGE UPLOAD ENDPOINT
@product_router.post(
    "/products/upload",
    response_model=ProductOut
)
async def add_product_with_image(
    name: str = Form(..., min_length=1, max_length=120),
    price: float = Form(..., ge=0),
    stock: int = Form(..., ge=0),
    image: Optional[UploadFile] = File(None),
    db=Depends(get_db),
):
    image_path = None
    saved_file = None

    try:
        if image is not None and image.filename:

            if image.content_type not in ALLOWED_IMAGE_TYPES:
                raise HTTPException(
                    status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                    detail="Only JPG, PNG, and WEBP images are allowed."
                )

            image_bytes = await image.read(MAX_IMAGE_SIZE + 1)

            if len(image_bytes) > MAX_IMAGE_SIZE:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail="Image must not exceed 5 MB."
                )

            extension = ALLOWED_IMAGE_TYPES[image.content_type]

            UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

            filename = f"{uuid4().hex}{extension}"

            saved_file = UPLOAD_DIR / filename

            saved_file.write_bytes(image_bytes)

            image_path = f"/static/uploads/products/{filename}"

        product = ProductCreate(
            name=name.strip(),
            price=price,
            stock=stock,
        )

        return product_controller.create_product(
            db,
            product,
            image_path=image_path,
        )

    except Exception:
        if saved_file is not None and saved_file.exists():
            saved_file.unlink()
        raise

    finally:
        if image is not None:
            await image.close()


# GET PRODUCTS
@product_router.get(
    "/products",
    response_model=list[ProductOut]
)
def list_products(
    search: Optional[str] = Query(None),
    db=Depends(get_db),
):
    return product_controller.get_products(
        db,
        search=search
    )


# UPDATE PRODUCT
@product_router.put(
    "/products/{product_id}",
    response_model=ProductOut
)
def update_product(
    product_id: int,
    product: ProductUpdate,
    db=Depends(get_db),
):
    return product_controller.update_product(
        db,
        product_id,
        product
    )


# DELETE PRODUCT
@product_router.delete("/products/{product_id}")
def delete_product(product_id: int, db=Depends(get_db)):
    return product_controller.delete_product(
        db,
        product_id
    )


# ==========================================
# SALES
# ==========================================

@sale_router.post("/sales", response_model=SaleOut)
def add_sale(sale: SaleCreate, db=Depends(get_db)):
    return sale_controller.record_sale(db, sale)


@sale_router.get("/sales", response_model=list[SaleOut])
def list_sales(
    search: Optional[str] = Query(None),
    min_amount: Optional[float] = Query(None),
    max_amount: Optional[float] = Query(None),
    db=Depends(get_db),
):
    return sale_controller.get_sales(
        db,
        search=search,
        min_amount=min_amount,
        max_amount=max_amount
    )


@sale_router.put("/sales/{sale_id}", response_model=SaleOut)
def update_sale(
    sale_id: int,
    sale: SaleUpdate,
    db=Depends(get_db),
):
    return sale_controller.update_sale(db, sale_id, sale)


@sale_router.delete("/sales/{sale_id}")
def delete_sale(sale_id: int, db=Depends(get_db)):
    return sale_controller.delete_sale(db, sale_id)


# ==========================================
# EXPENSES
# ==========================================

@expense_router.post("/expenses", response_model=ExpenseOut)
def add_expense(expense: ExpenseCreate, db=Depends(get_db)):
    return expense_controller.record_expense(db, expense)


@expense_router.get("/expenses", response_model=list[ExpenseOut])
def list_expenses(
    search: Optional[str] = Query(None),
    min_amount: Optional[float] = Query(None),
    max_amount: Optional[float] = Query(None),
    db=Depends(get_db),
):
    return expense_controller.get_expenses(
        db,
        search=search,
        min_amount=min_amount,
        max_amount=max_amount
    )


@expense_router.put(
    "/expenses/{expense_id}",
    response_model=ExpenseOut
)
def update_expense(
    expense_id: int,
    expense: ExpenseUpdate,
    db=Depends(get_db),
):
    return expense_controller.update_expense(
        db,
        expense_id,
        expense
    )


@expense_router.delete("/expenses/{expense_id}")
def delete_expense(expense_id: int, db=Depends(get_db)):
    return expense_controller.delete_expense(
        db,
        expense_id
    )

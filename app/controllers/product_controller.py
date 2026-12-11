
from typing import Optional

from fastapi import HTTPException, status

from app.schemas.schemas import ProductCreate, ProductUpdate


def create_product(
    conn,
    product: ProductCreate,
    image_path: Optional[str] = None
):
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO products (
                name,
                price,
                stock,
                image_path
            )
            VALUES (%s, %s, %s, %s)
            RETURNING
                id,
                name,
                price,
                stock,
                image_path,
                created_at
            """,
            (
                product.name.strip(),
                product.price,
                product.stock,
                image_path,
            ),
        )

        row = cur.fetchone()

    conn.commit()
    return row


def get_products(conn, search: Optional[str] = None):
    with conn.cursor() as cur:

        if search:
            cur.execute(
                """
                SELECT
                    id,
                    name,
                    price,
                    stock,
                    image_path,
                    created_at
                FROM products
                WHERE name ILIKE %s
                ORDER BY id DESC
                """,
                (f"%{search.strip()}%",),
            )

        else:
            cur.execute(
                """
                SELECT
                    id,
                    name,
                    price,
                    stock,
                    image_path,
                    created_at
                FROM products
                ORDER BY id DESC
                """
            )

        return cur.fetchall()


def get_product_by_id(conn, product_id: int):
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT
                id,
                name,
                price,
                stock,
                image_path,
                created_at
            FROM products
            WHERE id = %s
            """,
            (product_id,),
        )

        row = cur.fetchone()

    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )

    return row


def update_product(conn, product_id: int, product: ProductUpdate):
    existing = get_product_by_id(conn, product_id)

    new_name = (
        product.name.strip()
        if product.name is not None
        else existing["name"]
    )

    new_price = (
        product.price
        if product.price is not None
        else existing["price"]
    )

    new_stock = (
        product.stock
        if product.stock is not None
        else existing["stock"]
    )

    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE products
            SET
                name = %s,
                price = %s,
                stock = %s
            WHERE id = %s
            RETURNING
                id,
                name,
                price,
                stock,
                image_path,
                created_at
            """,
            (
                new_name,
                new_price,
                new_stock,
                product_id,
            ),
        )

        updated = cur.fetchone()

    conn.commit()
    return updated


def delete_product(conn, product_id: int):
    get_product_by_id(conn, product_id)

    with conn.cursor() as cur:
        cur.execute(
            "DELETE FROM products WHERE id = %s",
            (product_id,),
        )

    conn.commit()

    return {
        "message": "Product deleted successfully"
    }

from typing import Optional
from fastapi import HTTPException, status
from app.schemas.schemas import SaleCreate, SaleUpdate


def record_sale(conn, sale: SaleCreate):
    with conn.cursor() as cur:
        cur.execute(
            "SELECT id, name, price, stock FROM products WHERE id = %s",
            (sale.product_id,),
        )
        product = cur.fetchone()
        if not product:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")

        if product["stock"] < sale.quantity:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Insufficient stock. Available stock: {product['stock']}",
            )

        unit_price = float(product["price"])
        total_amount = unit_price * sale.quantity
        new_stock = product["stock"] - sale.quantity

        cur.execute("UPDATE products SET stock = %s WHERE id = %s", (new_stock, sale.product_id))
        cur.execute(
            """
            INSERT INTO sales (product_id, quantity, unit_price, total_amount)
            VALUES (%s, %s, %s, %s)
            RETURNING id, product_id, quantity, unit_price, total_amount, created_at
            """,
            (sale.product_id, sale.quantity, unit_price, total_amount),
        )
        created = cur.fetchone()
    conn.commit()
    created["product_name"] = product["name"]
    return created


def get_sales(
    conn,
    search: Optional[str] = None,
    min_amount: Optional[float] = None,
    max_amount: Optional[float] = None,
):
    query = """
        SELECT s.id, s.product_id, p.name AS product_name, s.quantity,
               s.unit_price, s.total_amount, s.created_at
        FROM sales s
        LEFT JOIN products p ON s.product_id = p.id
        WHERE 1=1
    """
    params = []

    if search:
        query += " AND p.name ILIKE %s"
        params.append(f"%{search.strip()}%")
    if min_amount is not None:
        query += " AND s.total_amount >= %s"
        params.append(min_amount)
    if max_amount is not None:
        query += " AND s.total_amount <= %s"
        params.append(max_amount)

    query += " ORDER BY s.created_at DESC, s.id DESC"

    with conn.cursor() as cur:
        cur.execute(query, params)
        return cur.fetchall()


def update_sale(conn, sale_id: int, sale_update: SaleUpdate):
    with conn.cursor() as cur:
        cur.execute(
            "SELECT id, product_id, quantity, unit_price FROM sales WHERE id = %s",
            (sale_id,),
        )
        existing_sale = cur.fetchone()
        if not existing_sale:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sale record not found")

        diff_qty = sale_update.quantity - existing_sale["quantity"]
        product_name = None

        if existing_sale["product_id"] is not None:
            cur.execute(
                "SELECT id, name, stock FROM products WHERE id = %s",
                (existing_sale["product_id"],),
            )
            product = cur.fetchone()
            if product:
                product_name = product["name"]
                if diff_qty > 0 and product["stock"] < diff_qty:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Insufficient stock for update. Available: {product['stock']}",
                    )
                cur.execute(
                    "UPDATE products SET stock = stock - %s WHERE id = %s",
                    (diff_qty, product["id"]),
                )

        new_total = float(existing_sale["unit_price"]) * sale_update.quantity
        cur.execute(
            """
            UPDATE sales
            SET quantity = %s, total_amount = %s
            WHERE id = %s
            RETURNING id, product_id, quantity, unit_price, total_amount, created_at
            """,
            (sale_update.quantity, new_total, sale_id),
        )
        updated = cur.fetchone()
    conn.commit()
    updated["product_name"] = product_name
    return updated


def delete_sale(conn, sale_id: int):
    with conn.cursor() as cur:
        cur.execute("SELECT id, product_id, quantity FROM sales WHERE id = %s", (sale_id,))
        existing = cur.fetchone()
        if not existing:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sale record not found")

        if existing["product_id"] is not None:
            cur.execute(
                "UPDATE products SET stock = stock + %s WHERE id = %s",
                (existing["quantity"], existing["product_id"]),
            )
        cur.execute("DELETE FROM sales WHERE id = %s", (sale_id,))
    conn.commit()
    return {"message": "Sale deleted and stock restored"}
from typing import Optional
from fastapi import HTTPException, status
from app.schemas.schemas import ExpenseCreate, ExpenseUpdate


def record_expense(conn, expense: ExpenseCreate):
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO expenses (title, amount)
            VALUES (%s, %s)
            RETURNING id, title, amount, created_at
            """,
            (expense.title.strip(), expense.amount),
        )
        created = cur.fetchone()
    conn.commit()
    return created


def get_expenses(
    conn,
    search: Optional[str] = None,
    min_amount: Optional[float] = None,
    max_amount: Optional[float] = None,
):
    query = "SELECT id, title, amount, created_at FROM expenses WHERE 1=1"
    params = []

    if search:
        query += " AND title ILIKE %s"
        params.append(f"%{search.strip()}%")
    if min_amount is not None:
        query += " AND amount >= %s"
        params.append(min_amount)
    if max_amount is not None:
        query += " AND amount <= %s"
        params.append(max_amount)

    query += " ORDER BY created_at DESC, id DESC"

    with conn.cursor() as cur:
        cur.execute(query, params)
        return cur.fetchall()


def update_expense(conn, expense_id: int, expense_update: ExpenseUpdate):
    with conn.cursor() as cur:
        cur.execute("SELECT id, title, amount FROM expenses WHERE id = %s", (expense_id,))
        existing = cur.fetchone()
        if not existing:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Expense not found")

        new_title = expense_update.title.strip() if expense_update.title is not None else existing["title"]
        new_amount = expense_update.amount if expense_update.amount is not None else existing["amount"]

        cur.execute(
            """
            UPDATE expenses
            SET title = %s, amount = %s
            WHERE id = %s
            RETURNING id, title, amount, created_at
            """,
            (new_title, new_amount, expense_id),
        )
        updated = cur.fetchone()
    conn.commit()
    return updated


def delete_expense(conn, expense_id: int):
    with conn.cursor() as cur:
        cur.execute("DELETE FROM expenses WHERE id = %s RETURNING id", (expense_id,))
        deleted = cur.fetchone()
        if not deleted:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Expense not found")
    conn.commit()
    return {"message": "Expense deleted successfully"}
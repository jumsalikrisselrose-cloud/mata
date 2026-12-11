def _period_totals(cur, interval_sql: str, label: str):
    cur.execute(
        f"""
        SELECT COALESCE(SUM(total_amount), 0) AS total
        FROM sales
        WHERE created_at >= NOW() - INTERVAL '{interval_sql}'
        """
    )
    sales_val = float(cur.fetchone()["total"])

    cur.execute(
        f"""
        SELECT COALESCE(SUM(amount), 0) AS total
        FROM expenses
        WHERE created_at >= NOW() - INTERVAL '{interval_sql}'
        """
    )
    expenses_val = float(cur.fetchone()["total"])

    return {
        "period": label,
        "total_sales": sales_val,
        "total_expenses": expenses_val,
        "estimated_income": sales_val - expenses_val,
    }


def get_dashboard_summary(conn):
    with conn.cursor() as cur:
        cur.execute("SELECT COALESCE(SUM(total_amount), 0) AS total FROM sales")
        all_sales = float(cur.fetchone()["total"])

        cur.execute("SELECT COALESCE(SUM(amount), 0) AS total FROM expenses")
        all_expenses = float(cur.fetchone()["total"])

        daily = _period_totals(cur, "1 day", "daily")
        weekly = _period_totals(cur, "7 days", "weekly")
        monthly = _period_totals(cur, "30 days", "monthly")

    return {
        "total_sales": all_sales,
        "total_expenses": all_expenses,
        "estimated_income": all_sales - all_expenses,
        "daily": daily,
        "weekly": weekly,
        "monthly": monthly,
    }
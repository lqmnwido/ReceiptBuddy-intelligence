"""Intelligence routers — AI chat, analytics, reports."""
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func

from common.database import get_db
from common.models import Expense, Employee, Attendance, Leave, InventoryItem
from common.repositories import ExpenseRepository
from common.schemas import AIChatRequest, AIChatResponse, AnalyticsKPIs
from common.dependencies import get_current_user, get_admin_user

router = APIRouter(tags=["Intelligence"])


# ─── AI CHAT ─────────────────────────────────────────

@router.post("/ai/chat", response_model=AIChatResponse)
async def ai_chat(
    req: AIChatRequest,
    db: Session = Depends(get_db),
    _=Depends(get_current_user),
):
    """Chat with business data using RAG (requires Ollama + Qdrant)."""
    # Gather context data for the LLM
    context_parts = []

    total_exp = db.query(func.sum(Expense.amount)).scalar() or 0
    exp_count = db.query(Expense).count()
    context_parts.append(f"Total expenses: {exp_count} records totaling RM {total_exp:.2f}")

    emp_count = db.query(Employee).filter(Employee.is_active == True).count()
    context_parts.append(f"Active employees: {emp_count}")

    today_str = datetime.utcnow().strftime("%Y-%m-%d")
    present = db.query(Attendance).filter(Attendance.date == today_str).count()
    context_parts.append(f"Employees present today: {present}")

    low_stock = db.query(InventoryItem).filter(
        InventoryItem.quantity <= InventoryItem.min_stock
    ).count()
    context_parts.append(f"Low stock items: {low_stock}")

    pending = db.query(Leave).filter(Leave.status == "pending").count()
    context_parts.append(f"Pending leave requests: {pending}")

    context = "\n".join(context_parts)

    # Try to use Ollama LLM, fall back to context-based response
    try:
        from services.intelligence.app.chat import get_business_chat
        result = await get_business_chat().answer(req.query, context)
        return AIChatResponse(**result)
    except Exception:
        return AIChatResponse(
            answer=f"I can see your business data:\n\n{context}\n\nI'm a lightweight response (AI service is still loading). Full RAG chat requires Ollama and Qdrant running.",
            context_used=True,
        )


# ─── ANALYTICS ───────────────────────────────────────

@router.get("/analytics/kpis", response_model=AnalyticsKPIs)
def get_kpis(db: Session = Depends(get_db), _=Depends(get_current_user)):
    """Get dashboard KPIs."""
    today = datetime.utcnow().strftime("%Y-%m-%d")
    first_of_month = datetime.utcnow().replace(day=1).strftime("%Y-%m-%d")

    total_exp = db.query(func.sum(Expense.amount)).filter(
        Expense.date >= first_of_month, Expense.date <= today
    ).scalar() or 0

    total_emp = db.query(Employee).filter(Employee.is_active == True).count()
    present = db.query(Attendance).filter(Attendance.date == today).count()
    avg_attendance = round(present / total_emp * 100, 1) if total_emp > 0 else 0

    pending_leave = db.query(Leave).filter(Leave.status == "pending").count()
    low_stock = db.query(InventoryItem).filter(
        InventoryItem.quantity <= InventoryItem.min_stock
    ).count()

    # Top expense category
    top_cat = db.query(
        Expense.category, func.sum(Expense.amount).label("total")
    ).group_by(Expense.category).order_by(func.sum(Expense.amount).desc()).first()

    return AnalyticsKPIs(
        total_expenses=round(total_exp, 2),
        avg_attendance_rate=avg_attendance,
        top_expense_category=top_cat.category if top_cat else "",
        pending_leave_requests=pending_leave,
        low_stock_items=low_stock,
    )


@router.get("/analytics/expense-trends")
def expense_trends(
    months: int = Query(6, ge=1, le=24),
    db: Session = Depends(get_db),
    _=Depends(get_current_user),
):
    """Get monthly expense trends."""
    data = {}
    for i in range(months):
        m = (datetime.utcnow().replace(day=1) - timedelta(days=i * 30)).strftime("%Y-%m")
        total = db.query(func.sum(Expense.amount)).filter(
            Expense.date.like(f"{m}%")
        ).scalar() or 0
        data[m] = round(total, 2)

    return {"monthly_data": data}


@router.get("/analytics/category-breakdown")
def category_breakdown(
    db: Session = Depends(get_db),
    _=Depends(get_current_user),
):
    """Get expense breakdown by category."""
    rows = db.query(
        Expense.category,
        func.sum(Expense.amount).label("total"),
        func.count(Expense.id).label("count"),
    ).group_by(Expense.category).all()

    categories = []
    for row in rows:
        categories.append({
            "category": row.category,
            "total": round(float(row.total), 2),
            "count": row.count,
            "percentage": 0,  # Calculated client-side or after computing total
        })

    grand_total = sum(c["total"] for c in categories)
    for c in categories:
        c["percentage"] = round(c["total"] / grand_total * 100, 1) if grand_total > 0 else 0

    return {"categories": categories, "grand_total": round(grand_total, 2)}


# ─── REPORTS ─────────────────────────────────────────

@router.get("/reports/expenses")
def expense_report(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    format: str = Query("json"),
    db: Session = Depends(get_db),
    _=Depends(get_current_user),
):
    """Export expense report as JSON or CSV."""
    repo = ExpenseRepository(db)
    if start_date and end_date:
        expenses = repo.get_by_date_range(start_date, end_date)
    else:
        expenses = repo.list(order_by="date", descending=True, limit=500)

    data = [
        {
            "id": e.id,
            "date": e.date,
            "category": e.category,
            "amount": e.amount,
            "description": e.description,
        }
        for e in expenses
    ]

    if format == "csv":
        import csv, io
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=["id", "date", "category", "amount", "description"])
        writer.writeheader()
        writer.writerows(data)
        from fastapi.responses import Response
        return Response(
            content=output.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=expenses.csv"},
        )

    return {"data": data, "count": len(data)}


@router.get("/reports/attendance")
def attendance_report(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    _=Depends(get_current_user),
):
    """Export attendance report."""
    from common.repositories import AttendanceRepository
    repo = AttendanceRepository(db)
    records = repo.list(order_by="date", descending=True, limit=500)

    data = []
    for r in records:
        emp = db.query(Employee).filter(Employee.id == r.employee_id).first()
        data.append({
            "date": r.date,
            "employee_name": emp.name if emp else "Unknown",
            "clock_in": r.clock_in.isoformat() if r.clock_in else None,
            "clock_out": r.clock_out.isoformat() if r.clock_out else None,
            "hours_worked": r.hours_worked,
            "is_late": r.is_late,
        })

    return {"data": data, "count": len(data)}


@router.get("/reports/inventory")
def inventory_report(
    format: str = Query("json"),
    db: Session = Depends(get_db),
    _=Depends(get_current_user),
):
    """Export inventory report as JSON or CSV."""
    from common.repositories import InventoryRepository
    repo = InventoryRepository(db)
    items = repo.list()

    data = [
        {
            "id": item.id,
            "name": item.name,
            "category": item.category,
            "quantity": item.quantity,
            "min_stock": item.min_stock,
            "unit_price": item.unit_price,
            "supplier": item.supplier,
        }
        for item in items
    ]

    if format == "csv":
        import csv, io
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=["id", "name", "category", "quantity", "min_stock", "unit_price", "supplier"])
        writer.writeheader()
        writer.writerows(data)
        from fastapi.responses import Response
        return Response(
            content=output.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=inventory.csv"},
        )

    return {"data": data, "count": len(data)}


@router.get("/reports/financial-summary")
def financial_summary(
    db: Session = Depends(get_db),
    _=Depends(get_current_user),
):
    """Get financial summary for the dashboard."""
    total_exp = db.query(func.sum(Expense.amount)).scalar() or 0
    exp_count = db.query(Expense).count()

    # Payroll: sum of employee hourly_rate * 40h/week * 4 weeks (rough estimate)
    total_payroll = db.query(func.sum(Employee.hourly_rate * 40 * 4)).filter(
        Employee.is_active == True
    ).scalar() or 0

    total_hours = db.query(func.sum(Attendance.hours_worked)).scalar() or 0

    labor_cost_pct = round(total_payroll / total_exp * 100, 1) if total_exp > 0 else 0

    return {
        "total_expenses": round(total_exp, 2),
        "expense_count": exp_count,
        "payroll_cost": round(total_payroll, 2),
        "total_hours_worked": round(total_hours, 1),
        "labor_cost_percentage": labor_cost_pct,
    }


# ─── AI SERVICE HEALTH ───────────────────────────────

@router.get("/ai/health")
def ai_health():
    """Check AI service availability."""
    available = False
    try:
        from services.intelligence.app.llm import llm
        available = llm.is_available()
    except Exception:
        pass

    return {
        "ollama_available": available,
        "llm_model": "gemma4:e4b",
        "embedding_model": "nomic-embed-text-v1.5",
    }

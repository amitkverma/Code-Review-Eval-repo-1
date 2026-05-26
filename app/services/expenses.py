from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import Expense, User
from app.services.reports import invalidate_team_report


APPROVER_ROLES = {"manager", "owner"}


def approve_expense(db: Session, expense_id: int, current_user: User) -> Expense:
    expense = db.get(Expense, expense_id)
    if expense is None:
        raise HTTPException(status_code=404, detail="Expense not found")

    if current_user.role not in APPROVER_ROLES:
        raise HTTPException(status_code=403, detail="Insufficient role")

    expense.status = "approved"
    expense.approved_by_user_id = current_user.id
    db.commit()
    invalidate_team_report(expense.team_id)
    db.refresh(expense)
    return expense

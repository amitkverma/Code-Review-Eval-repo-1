from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import User
from app.schemas import ExpenseBatchApprovalRequest, ExpenseRead
from app.services.expenses import approve_expense


router = APIRouter(prefix="/expenses", tags=["expenses"])


@router.post("/{expense_id}/approve", response_model=ExpenseRead)
def approve_expense_route(
    expense_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return approve_expense(db, expense_id, current_user)


@router.post("/approve-batch", response_model=list[ExpenseRead])
def approve_expense_batch_route(
    payload: ExpenseBatchApprovalRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return [
        approve_expense(db, expense_id, current_user)
        for expense_id in payload.expense_ids
    ]

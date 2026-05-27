from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import User
from app.schemas import (
    PaymentAttemptRead,
    PaymentCreate,
    ProrationRead,
    ProrationRequest,
)
from app.services.billing import calculate_proration_cents, create_payment_attempt


router = APIRouter(prefix="/billing", tags=["billing"])


@router.post("/proration", response_model=ProrationRead)
def calculate_proration_route(
    payload: ProrationRequest,
    _current_user: User = Depends(get_current_user),
) -> ProrationRead:
    return ProrationRead(
        amount_cents=calculate_proration_cents(
            payload.amount_cents,
            payload.period_start,
            payload.period_end,
            payload.effective_at,
        )
    )


@router.post("/payments", response_model=PaymentAttemptRead, status_code=201)
def create_payment_route(
    payload: PaymentCreate,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    payment_attempt, created = create_payment_attempt(db, payload, current_user)
    if not created:
        response.status_code = 200
    return payment_attempt


@router.post("/payments/retry", response_model=PaymentAttemptRead, status_code=201)
def retry_payment_route(
    payload: PaymentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    payment_attempt, _created = create_payment_attempt(db, payload, current_user)
    return payment_attempt

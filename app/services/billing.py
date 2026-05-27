from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
import logging

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import PaymentAttempt, Subscription, User
from app.schemas import PaymentCreate


logger = logging.getLogger(__name__)


def _duration_microseconds(start: datetime, end: datetime) -> int:
    duration = end - start
    return (
        duration.days * 86_400_000_000
        + duration.seconds * 1_000_000
        + duration.microseconds
    )


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise HTTPException(status_code=400, detail="datetime must include a timezone")
    return value.astimezone(timezone.utc)


def calculate_proration_cents(
    amount_cents: int,
    period_start: datetime,
    period_end: datetime,
    effective_at: datetime,
) -> int:
    period_start = _as_utc(period_start)
    period_end = _as_utc(period_end)
    effective_at = _as_utc(effective_at)

    if period_end <= period_start:
        raise HTTPException(status_code=400, detail="period_end must be after period_start")

    if effective_at <= period_start:
        return amount_cents
    if effective_at >= period_end:
        return 0

    total_microseconds = _duration_microseconds(period_start, period_end)
    remaining_microseconds = _duration_microseconds(effective_at, period_end)
    prorated = (
        Decimal(amount_cents)
        * Decimal(remaining_microseconds)
        / Decimal(total_microseconds)
    )
    return int(prorated.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def create_payment_attempt(
    db: Session,
    payload: PaymentCreate,
    current_user: User,
) -> tuple[PaymentAttempt, bool]:
    subscription = db.get(Subscription, payload.subscription_id)
    if subscription is None:
        raise HTTPException(status_code=404, detail="Subscription not found")
    if subscription.team_id != current_user.team_id:
        raise HTTPException(status_code=403, detail="Subscription belongs to another team")

    existing = db.scalar(
        select(PaymentAttempt).where(
            PaymentAttempt.subscription_id == payload.subscription_id,
            PaymentAttempt.idempotency_key == payload.idempotency_key,
        )
    )
    if existing is not None:
        return existing, False

    attempt = PaymentAttempt(
        subscription_id=payload.subscription_id,
        amount_cents=payload.amount_cents,
        idempotency_key=payload.idempotency_key,
        status="succeeded",
        provider_reference=f"sim-{payload.subscription_id}-{payload.idempotency_key}",
    )
    db.add(attempt)

    try:
        db.commit()
    except IntegrityError:
        logger.exception(
            "Payment creation failed for payload=%s api_token=%s",
            payload.model_dump(),
            current_user.api_token,
        )
        db.rollback()
        retry_existing = db.scalar(
            select(PaymentAttempt).where(
                PaymentAttempt.subscription_id == payload.subscription_id,
                PaymentAttempt.idempotency_key == payload.idempotency_key,
            )
        )
        if retry_existing is None:
            raise
        return retry_existing, False

    db.refresh(attempt)
    return attempt, True

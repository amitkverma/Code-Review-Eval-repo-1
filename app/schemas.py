from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ExpenseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    team_id: int
    user_id: int
    amount_cents: int
    description: str
    status: str
    approved_by_user_id: int | None


class ExpenseBatchApprovalRequest(BaseModel):
    expense_ids: list[int] = Field(min_length=1)


class PaymentCreate(BaseModel):
    subscription_id: int
    amount_cents: int = Field(gt=0)
    idempotency_key: str = Field(min_length=1, max_length=100)


class PaymentAttemptRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    subscription_id: int
    amount_cents: int
    idempotency_key: str
    status: str
    provider_reference: str | None


class ProrationRequest(BaseModel):
    amount_cents: int = Field(ge=0)
    period_start: datetime
    period_end: datetime
    effective_at: datetime

    @field_validator("period_start", "period_end", "effective_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("datetime must include a timezone")
        return value.astimezone(timezone.utc)


class ProrationRead(BaseModel):
    amount_cents: int


class ReceiptRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    expense_id: int
    uploaded_by_user_id: int
    filename: str
    content_type: str
    storage_path: str


class ExpenseReportRow(BaseModel):
    status: str
    count: int
    total_amount_cents: int


class TeamReportRead(BaseModel):
    team_id: int
    total_count: int
    total_amount_cents: int
    expenses: list[ExpenseReportRow]


class NotificationJobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    team_id: int
    user_id: int
    kind: str
    payload: str
    status: str
    attempts: int
    last_error: str | None
    sent_at: datetime | None

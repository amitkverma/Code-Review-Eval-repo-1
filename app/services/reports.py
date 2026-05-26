from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Expense, User
from app.schemas import ExpenseReportRow, TeamReportRead
from app.services.cache import cache, make_cache_key


def team_report_cache_key(team_id: int) -> str:
    return make_cache_key("team-report", team_id=team_id)


def invalidate_team_report(team_id: int) -> None:
    cache.delete(team_report_cache_key(team_id))


def get_team_report(db: Session, current_user: User) -> TeamReportRead:
    cache_key = team_report_cache_key(current_user.team_id)
    cached_report = cache.get(cache_key)
    if cached_report is not None:
        return cached_report

    totals: dict[str, dict[str, int]] = {}
    users = db.scalars(
        select(User).where(User.team_id == current_user.team_id).order_by(User.id)
    ).all()
    for user in users:
        user_expenses = db.scalars(
            select(Expense).where(Expense.user_id == user.id).order_by(Expense.id)
        ).all()
        for expense in user_expenses:
            bucket = totals.setdefault(
                expense.status,
                {"count": 0, "total_amount_cents": 0},
            )
            bucket["count"] += 1
            bucket["total_amount_cents"] += expense.amount_cents

    expenses = [
        ExpenseReportRow(
            status=status,
            count=totals_for_status["count"],
            total_amount_cents=totals_for_status["total_amount_cents"],
        )
        for status, totals_for_status in sorted(totals.items())
    ]
    report = TeamReportRead(
        team_id=current_user.team_id,
        total_count=sum(row.count for row in expenses),
        total_amount_cents=sum(row.total_amount_cents for row in expenses),
        expenses=expenses,
    )
    cache.set(cache_key, report)
    return report

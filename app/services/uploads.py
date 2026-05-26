from fastapi import HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.models import Expense, Receipt, User


def _safe_pdf_filename(filename: str | None, content_type: str | None) -> str:
    if not filename:
        raise HTTPException(status_code=400, detail="Filename is required")

    return filename


def create_receipt_metadata(
    db: Session,
    expense_id: int,
    upload: UploadFile,
    current_user: User,
) -> Receipt:
    expense = db.get(Expense, expense_id)
    if expense is None:
        raise HTTPException(status_code=404, detail="Expense not found")
    if expense.team_id != current_user.team_id:
        raise HTTPException(status_code=403, detail="Expense belongs to another team")

    filename = _safe_pdf_filename(upload.filename, upload.content_type)
    receipt = Receipt(
        expense_id=expense.id,
        uploaded_by_user_id=current_user.id,
        filename=filename,
        content_type=upload.content_type or "",
        storage_path=f"receipts/team-{current_user.team_id}/expense-{expense.id}/{filename}",
    )
    db.add(receipt)
    db.commit()
    db.refresh(receipt)
    return receipt

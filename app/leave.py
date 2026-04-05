"""
Leave CRUD operations + admin approve/reject.
"""

from datetime import date
from typing import List, Dict
from sqlalchemy.orm import Session

from app.models import Leave, LeaveStatus, LeaveType


def create_leave(db: Session, user_id: int, leave_type: str,
                 start_date: date, end_date: date, reason: str = "") -> Leave:
    leave = Leave(
        user_id=user_id,
        leave_type=LeaveType(leave_type),
        start_date=start_date,
        end_date=end_date,
        reason=reason,
        status=LeaveStatus.PENDING,
    )
    db.add(leave)
    db.commit()
    db.refresh(leave)
    return leave


def get_user_leaves(db: Session, user_id: int) -> List[Leave]:
    return (
        db.query(Leave)
        .filter(Leave.user_id == user_id)
        .order_by(Leave.applied_at.desc())
        .all()
    )


def get_all_leaves(db: Session) -> List[Leave]:
    """Admin: get all leave requests."""
    return db.query(Leave).order_by(Leave.applied_at.desc()).all()


def get_pending_leaves(db: Session) -> List[Leave]:
    """Admin: get pending leave requests."""
    return (
        db.query(Leave)
        .filter(Leave.status == LeaveStatus.PENDING)
        .order_by(Leave.applied_at.asc())
        .all()
    )


def update_leave_status(db: Session, leave_id: int, new_status: str, remark: str = "") -> Leave:
    """Admin: approve or reject a leave."""
    leave = db.query(Leave).filter(Leave.id == leave_id).first()
    if not leave:
        return None
    leave.status = LeaveStatus(new_status)
    leave.admin_remark = remark
    db.commit()
    db.refresh(leave)
    return leave


def get_leave_stats(db: Session, user_id: int) -> Dict[str, int]:
    leaves = db.query(Leave).filter(Leave.user_id == user_id).all()
    return {
        "total": len(leaves),
        "pending": sum(1 for l in leaves if l.status == LeaveStatus.PENDING),
        "approved": sum(1 for l in leaves if l.status == LeaveStatus.APPROVED),
        "rejected": sum(1 for l in leaves if l.status == LeaveStatus.REJECTED),
    }

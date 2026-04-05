"""
Pydantic schemas for request/response validation.
"""

from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, EmailStr


# ---------- Auth ----------

class UserCreate(BaseModel):
    name: str
    email: str
    password: str
    department: str


class UserLogin(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    id: int
    name: str
    email: str
    department: str
    is_admin: bool

    class Config:
        from_attributes = True


# ---------- Leaves ----------

class LeaveCreate(BaseModel):
    leave_type: str
    start_date: date
    end_date: date
    reason: Optional[str] = ""


class LeaveAction(BaseModel):
    action: str  # "approved" or "rejected"
    remark: Optional[str] = ""


class LeaveOut(BaseModel):
    id: int
    leave_type: str
    start_date: date
    end_date: date
    reason: Optional[str]
    status: str
    admin_remark: Optional[str]
    applied_at: datetime

    class Config:
        from_attributes = True


# ---------- Chat ----------

class ChatRequest(BaseModel):
    question: str


class ChatResponse(BaseModel):
    answer: str

"""
Employee Leave Management System with AI Chatbot.
Main FastAPI application with all page routes.
"""

from dotenv import load_dotenv
load_dotenv()

import logging
from datetime import date
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Depends, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import engine, get_db, Base
from app.models import User, Leave
from app.auth import (
    hash_password, verify_password, create_access_token,
    get_current_user, require_admin,
)
from app.leave import (
    create_leave, get_user_leaves, get_leave_stats,
    get_pending_leaves, get_all_leaves, update_leave_status,
)
from app.chatbot import router as chatbot_router
from app.rag_pipeline import initialize_rag

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-8s %(name)s — %(message)s")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created.")

    # Seed admin user if none exists
    from app.database import SessionLocal
    db = SessionLocal()
    admin = db.query(User).filter(User.is_admin == True).first()
    if not admin:
        admin = User(
            name="Admin", email="admin@company.com",
            password_hash=hash_password("admin123"),
            department="HR", is_admin=True,
        )
        db.add(admin)
        db.commit()
        logger.info("Default admin created: admin@company.com / admin123")
    db.close()

    logger.info("Initializing RAG pipeline...")
    if initialize_rag():
        logger.info("RAG pipeline ready.")
    else:
        logger.warning("RAG not ready — upload documents via /chatbot.")

    yield
    logger.info("Shutting down.")


app = FastAPI(title="Employee Leave Management System", version="2.0.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="static"), name="static")
app.include_router(chatbot_router)

templates = Jinja2Templates(directory="templates")


# ═══════════════════════════════ Public Routes ═══════════════════════════════

@app.get("/", response_class=HTMLResponse)
async def login_page(request: Request, error: str = "", success: str = ""):
    return templates.TemplateResponse(
        name="login.html", request=request, context={"error": error, "success": success},
    )


@app.get("/signup", response_class=HTMLResponse)
async def signup_page(request: Request, error: str = ""):
    return templates.TemplateResponse(
        name="signup.html", request=request, context={"error": error},
    )


@app.post("/signup")
async def signup(
    request: Request, name: str = Form(...), email: str = Form(...),
    password: str = Form(...), department: str = Form(...),
    db: Session = Depends(get_db),
):
    if db.query(User).filter(User.email == email).first():
        return templates.TemplateResponse(
            name="signup.html", request=request, context={"error": "Email already registered."},
        )
    db.add(User(
        name=name, email=email,
        password_hash=hash_password(password), department=department,
    ))
    db.commit()
    return RedirectResponse(url="/?success=Account created! Please login.", status_code=302)


@app.post("/login")
async def login(
    request: Request, email: str = Form(...), password: str = Form(...),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(password, user.password_hash):
        return templates.TemplateResponse(
            name="login.html", request=request, context={"error": "Invalid email or password."},
        )
    token = create_access_token({"user_id": user.id, "email": user.email})
    resp = RedirectResponse(url="/dashboard", status_code=302)
    resp.set_cookie("access_token", token, httponly=True, max_age=86400, samesite="lax")
    return resp


# ═══════════════════════════════ Protected Routes ═══════════════════════════════

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(
    request: Request, current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stats = get_leave_stats(db, current_user.id)
    pending_count = len(get_pending_leaves(db)) if current_user.is_admin else 0
    return templates.TemplateResponse(
        name="dashboard.html", request=request,
        context={"user": current_user, "stats": stats, "pending_count": pending_count},
    )


@app.get("/apply_leave", response_class=HTMLResponse)
async def apply_leave_page(
    request: Request, current_user: User = Depends(get_current_user),
    success: str = "", error: str = "",
):
    return templates.TemplateResponse(
        name="apply_leave.html", request=request,
        context={"user": current_user, "success": success, "error": error},
    )


@app.post("/apply_leave")
async def apply_leave(
    request: Request, leave_type: str = Form(...), start_date: str = Form(...),
    end_date: str = Form(...), reason: str = Form(""),
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    try:
        sd, ed = date.fromisoformat(start_date), date.fromisoformat(end_date)
    except ValueError:
        return templates.TemplateResponse(
            name="apply_leave.html", request=request,
            context={"user": current_user, "error": "Invalid date format."},
        )
    if ed < sd:
        return templates.TemplateResponse(
            name="apply_leave.html", request=request,
            context={"user": current_user, "error": "End date must be after start date."},
        )
    create_leave(db, current_user.id, leave_type, sd, ed, reason)
    return RedirectResponse(url="/apply_leave?success=Leave submitted!", status_code=302)


@app.get("/my_leaves", response_class=HTMLResponse)
async def my_leaves(
    request: Request, current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    leaves = get_user_leaves(db, current_user.id)
    return templates.TemplateResponse(
        name="my_leaves.html", request=request,
        context={"user": current_user, "leaves": leaves},
    )


# ═══════════════════════════════ Admin Routes ═══════════════════════════════

@app.get("/admin/leaves", response_class=HTMLResponse)
async def admin_leaves_page(
    request: Request, current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    leaves = get_all_leaves(db)
    return templates.TemplateResponse(
        name="admin_leaves.html", request=request,
        context={"user": current_user, "leaves": leaves},
    )


@app.post("/admin/leaves/{leave_id}/action")
async def admin_leave_action(
    leave_id: int, request: Request,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    body = await request.json()
    action = body.get("action")
    remark = body.get("remark", "")
    if action not in ("approved", "rejected"):
        return JSONResponse(status_code=400, content={"error": "Invalid action."})
    leave = update_leave_status(db, leave_id, action, remark)
    if not leave:
        return JSONResponse(status_code=404, content={"error": "Leave not found."})
    return JSONResponse(content={"message": f"Leave {action}."})


from fastapi.responses import JSONResponse


@app.get("/logout")
async def logout():
    resp = RedirectResponse(url="/", status_code=302)
    resp.delete_cookie("access_token")
    return resp


@app.exception_handler(HTTPException)
async def auth_handler(request: Request, exc: HTTPException):
    if exc.status_code == 401:
        return RedirectResponse(url="/?error=Please login first.", status_code=302)
    if exc.status_code == 403:
        return RedirectResponse(url="/dashboard?error=Admin access required.", status_code=302)
    raise exc

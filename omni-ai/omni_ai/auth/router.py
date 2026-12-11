"""Router auth: register / login / me / admin-ping (dùng để test RBAC)."""
from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm

from ..core.database import get_db
from ..core.exceptions import PermissionDenied
from ..security.deps import get_current_admin, get_current_user
from .models import User
from .schemas import Token, UserCreate, UserOut
from .service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", status_code=201, response_model=UserOut, summary="Đăng ký (user đầu tiên = admin)")
def register(payload: UserCreate, db=Depends(get_db)):
    return AuthService(db).register(payload.email, payload.password)


@router.post("/login", response_model=Token, summary="Đăng nhập → JWT")
def login(form: OAuth2PasswordRequestForm = Depends(), db=Depends(get_db)):
    user = AuthService(db).authenticate(form.username, form.password)
    return Token(access_token=AuthService.token_for(user))


@router.get("/me", response_model=UserOut, summary="Thông tin tôi")
def me(user: User = Depends(get_current_user)):
    return user


@router.get("/admin/ping", summary="RBAC smoke test — chỉ admin (403 nếu customer)")
def admin_ping(admin: User = Depends(get_current_admin)):
    return {"pong": True, "admin": admin.email}


@router.get("/admin/users", response_model=list[UserOut], summary="Danh sách users (chỉ admin)")
def list_users(admin: User = Depends(get_current_admin), db=Depends(get_db)):
    from .repo import UserRepository
    return UserRepository(db).db.query(User).order_by(User.id).all()


@router.delete("/admin/users/{user_id}", status_code=204, summary="Xoá user (chỉ admin, không tự xoá mình)")
def delete_user(user_id: int, admin: User = Depends(get_current_admin), db=Depends(get_db)):
    if admin.id == user_id:
        raise PermissionDenied("Không thể tự xoá tài khoản admin đang đăng nhập")
    from .repo import UserRepository
    user = db.get(User, user_id)
    if user is None:
        from ..core.exceptions import NotFoundError
        raise NotFoundError(f"Không có user id={user_id}")
    db.delete(user)
    db.commit()
    from ..security.audit import audit
    audit(db, admin.id, "admin_delete_user", f"đã xoá user {user.email} (id={user_id})")


@router.get("/admin/audit", summary="Nhật ký hoạt động (chỉ admin) — mục Security của prompt")
def audit_log(limit: int = 50, admin: User = Depends(get_current_admin), db=Depends(get_db)):
    from ..security.models import AuditLog
    rows = db.query(AuditLog).order_by(AuditLog.id.desc()).limit(min(limit, 200)).all()
    return [
        {"id": r.id, "user_id": r.user_id, "action": r.action, "detail": r.detail,
         "created_at": r.created_at.isoformat()}
        for r in rows
    ]

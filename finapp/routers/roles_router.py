from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from database import get_db, Role, User, UserRole
from schemas import RoleCreate, RoleOut, AssignRoleRequest
from auth import get_current_user, require_permission

router = APIRouter(prefix="", tags=["Roles & Permissions"])


# ── Role management ───────────────────────────────────────────────────────────

@router.post("/roles/create", response_model=RoleOut, status_code=201)
def create_role(
    payload: RoleCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("create_roles"))
):
    """Create a new role. Admin only."""
    if db.query(Role).filter(Role.name == payload.name).first():
        raise HTTPException(status_code=400, detail="Role already exists")
    role = Role(name=payload.name, permissions=",".join(payload.permissions))
    db.add(role)
    db.commit()
    db.refresh(role)
    return role


# ── User-role assignment ──────────────────────────────────────────────────────

@router.post("/users/assign-role", status_code=200)
def assign_role(
    payload: AssignRoleRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("manage_users"))
):
    """Assign a role to a user. Admin only."""
    user = db.query(User).filter(User.id == payload.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    role = db.query(Role).filter(Role.name == payload.role_name).first()
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")

    already = db.query(UserRole).filter(
        UserRole.user_id == user.id,
        UserRole.role_id == role.id
    ).first()
    if already:
        return {"message": "User already has this role"}

    db.add(UserRole(user_id=user.id, role_id=role.id))
    db.commit()
    return {"message": f"Role '{role.name}' assigned to '{user.username}'"}


@router.get("/users/{user_id}/roles", response_model=List[RoleOut])
def get_user_roles(
    user_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user)
):
    """Get all roles assigned to a user."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return [ur.role for ur in user.roles]


@router.get("/users/{user_id}/permissions")
def get_user_permissions_route(
    user_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user)
):
    """Get all permissions a user has via their roles."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    perms: set[str] = set()
    for ur in user.roles:
        for p in ur.role.permissions.split(","):
            perms.add(p.strip())
    return {"user_id": user_id, "permissions": sorted(perms)}

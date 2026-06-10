"""
User management routes (admin-only role assignment + listing).
"""
from typing import Annotated, List

from beanie import PydanticObjectId
from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import get_current_user, require_role
from app.models.user import User, UserRole
from app.schemas.user import UserOut, UserRoleUpdate

router = APIRouter(prefix="/users", tags=["Users"])


def _user_out(user: User) -> UserOut:
    return UserOut(
        id=str(user.id),
        full_name=user.full_name,
        email=user.email,
        role=user.role,
        wallet_address=user.wallet_address,
        is_active=user.is_active,
        created_at=user.created_at,
    )


@router.get("/", response_model=List[UserOut], dependencies=[Depends(require_role(UserRole.admin))])
async def list_users():
    """List all users. Admin only."""
    users = await User.find_all().to_list()
    return [_user_out(u) for u in users]


@router.get("/{user_id}", response_model=UserOut)
async def get_user(
    user_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
):
    """Get a user by ID. Admins can see anyone; others can only see themselves."""
    if current_user.role != UserRole.admin and str(current_user.id) != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    user = await User.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return _user_out(user)


@router.patch("/{user_id}/role", response_model=UserOut, dependencies=[Depends(require_role(UserRole.admin))])
async def update_role(user_id: str, body: UserRoleUpdate):
    """
    Assign a role to a user. Admin only.
    Citizens self-register; government / auditor / bank roles are granted here.
    """
    user = await User.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.role = body.role
    await user.save()
    return _user_out(user)


@router.patch("/{user_id}/wallet", response_model=UserOut)
async def link_wallet(
    user_id: str,
    wallet_address: str,
    current_user: Annotated[User, Depends(get_current_user)],
):
    """Link a MetaMask wallet address to the user's account."""
    if str(current_user.id) != user_id and current_user.role != UserRole.admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    user = await User.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.wallet_address = wallet_address.lower()
    await user.save()
    return _user_out(user)


@router.delete("/{user_id}", status_code=204, dependencies=[Depends(require_role(UserRole.admin))])
async def deactivate_user(user_id: str):
    """Deactivate (soft-delete) a user. Admin only."""
    user = await User.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.is_active = False
    await user.save()

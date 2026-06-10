"""
Notification routes — in-app notifications for the current user.
"""
from typing import Annotated, List

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.api.dependencies import get_current_user
from app.models.actions import Notification
from app.models.user import User

router = APIRouter(prefix="/notifications", tags=["Notifications"])


class NotificationOut(BaseModel):
    id:         str
    title:      str
    message:    str
    notif_type: str
    is_read:    bool
    created_at: str


def _notif_out(n: Notification) -> NotificationOut:
    return NotificationOut(
        id=str(n.id),
        title=n.title,
        message=n.message,
        notif_type=n.notif_type,
        is_read=n.is_read,
        created_at=n.created_at.isoformat(),
    )


@router.get("/", response_model=List[NotificationOut])
async def get_notifications(
    current_user: Annotated[User, Depends(get_current_user)],
    unread_only: bool = False,
):
    """Fetch notifications for the current user, newest first."""
    query = Notification.find(Notification.user_id == str(current_user.id))
    if unread_only:
        query = query.find(Notification.is_read == False)  # noqa: E712
    notifications = await query.sort(-Notification.created_at).to_list()
    return [_notif_out(n) for n in notifications]


@router.patch("/{notif_id}/read", response_model=NotificationOut)
async def mark_read(
    notif_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
):
    """Mark a single notification as read."""
    notif = await Notification.get(notif_id)
    if not notif or notif.user_id != str(current_user.id):
        raise HTTPException(status_code=404, detail="Notification not found")

    notif.is_read = True
    await notif.save()
    return _notif_out(notif)


@router.patch("/read-all", response_model=dict)
async def mark_all_read(current_user: Annotated[User, Depends(get_current_user)]):
    """Mark all notifications for the current user as read."""
    unread = await Notification.find(
        Notification.user_id == str(current_user.id),
        Notification.is_read == False,  # noqa: E712
    ).to_list()
    for n in unread:
        n.is_read = True
        await n.save()
    return {"marked_read": len(unread)}

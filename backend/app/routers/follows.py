from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.follow import Follow
from app.models.user import User
from app.services.dependencies import get_current_user

router = APIRouter(
    tags=["Follows"]
)


@router.post("/follow/{user_id}")
def follow_user(
        user_id: int,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    if current_user.id == user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot follow yourself"
        )

    target_user = db.query(User).filter(
        User.id == user_id
    ).first()

    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    existing_follow = db.query(Follow).filter(
        Follow.follower_id == current_user.id,
        Follow.followee_id == user_id
    ).first()

    if existing_follow:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Already following this user"
        )

    follow = Follow(
        follower_id=current_user.id,
        followee_id=user_id
    )

    db.add(follow)
    db.commit()
    db.refresh(follow)

    return {
        "message": "Followed successfully",
        "follower_id": current_user.id,
        "followee_id": user_id
    }


@router.delete("/follow/{user_id}")
def unfollow_user(
        user_id: int,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    follow = db.query(Follow).filter(
        Follow.follower_id == current_user.id,
        Follow.followee_id == user_id
    ).first()

    if not follow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Follow relation not found"
        )

    db.delete(follow)
    db.commit()

    return {
        "message": "Unfollowed successfully",
        "follower_id": current_user.id,
        "followee_id": user_id
    }


@router.get("/following/{user_id}")
def get_following(
        user_id: int,
        db: Session = Depends(get_db)
):
    follows = db.query(Follow).filter(
        Follow.follower_id == user_id
    ).all()

    result = []

    for follow in follows:
        user = db.query(User).filter(
            User.id == follow.followee_id
        ).first()

        if user:
            result.append({
                "id": user.id,
                "username": user.username,
                "email": user.email
            })

    return result

@router.get("/followers/{user_id}")
def get_followers(
        user_id: int,
        db: Session = Depends(get_db)
):
    follows = db.query(Follow).filter(
        Follow.followee_id == user_id
    ).all()

    result = []

    for follow in follows:
        user = db.query(User).filter(
            User.id == follow.follower_id
        ).first()

        if user:
            result.append({
                "id": user.id,
                "username": user.username,
                "email": user.email
            })

    return result
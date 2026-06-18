from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional

from app.database import get_db
from app.models.user import User
from app.models.post import Post
from app.models.follow import Follow
from app.models.like import Like
from app.routers.posts import serialize_post
from app.schemas.user import UserUpdate
from app.services.dependencies import get_current_user

router = APIRouter(
    prefix="/users",
    tags=["Users"]
)


@router.get("")
def get_users(
        search: Optional[str] = None,
        db: Session = Depends(get_db)
):
    query = db.query(User)

    if search:
        query = query.filter(
            User.username.ilike(f"%{search}%")
        )

    users = query.order_by(
        User.id.asc()
    ).all()

    return [
        {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "bio": user.bio,
            "interests": user.interests,
            "created_at": user.created_at
        }
        for user in users
    ]


@router.get("/{user_id}")
def get_user(
        user_id: int,
        db: Session = Depends(get_db)
):
    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    posts_count = db.query(Post).filter(
        Post.user_id == user_id
    ).count()

    following_count = db.query(Follow).filter(
        Follow.follower_id == user_id
    ).count()

    followers_count = db.query(Follow).filter(
        Follow.followee_id == user_id
    ).count()

    likes_received_count = db.query(Like).join(
        Post,
        Like.post_id == Post.id
    ).filter(
        Post.user_id == user_id
    ).count()

    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "bio": user.bio,
        "interests": user.interests,
        "created_at": user.created_at,
        "stats": {
            "posts_count": posts_count,
            "following_count": following_count,
            "followers_count": followers_count,
            "likes_received_count": likes_received_count
        }
    }


@router.get("/{user_id}/posts")
def get_user_posts(
        user_id: int,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    posts = db.query(Post).filter(
        Post.user_id == user_id
    ).order_by(
        Post.created_at.desc()
    ).all()

    return [
        serialize_post(
            db=db,
            post=post,
            username=user.username,
            current_user_id=current_user.id
        )
        for post in posts
    ]

@router.put("/me")
def update_me(
        user_data: UserUpdate,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    current_user.bio = user_data.bio
    current_user.interests = user_data.interests

    db.commit()
    db.refresh(current_user)

    return {
        "id": current_user.id,
        "username": current_user.username,
        "email": current_user.email,
        "bio": current_user.bio,
        "interests": current_user.interests,
        "created_at": current_user.created_at
    }

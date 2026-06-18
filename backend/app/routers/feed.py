from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.follow import Follow
from app.models.post import Post
from app.models.user import User
from app.routers.posts import serialize_post
from app.services.dependencies import get_current_user

router = APIRouter(
    tags=["Feed"]
)


@router.get("/feed")
def get_feed(
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    following_ids = db.query(Follow.followee_id).filter(
        Follow.follower_id == current_user.id
    ).all()

    user_ids = [item[0] for item in following_ids]
    

    posts = db.query(Post).filter(
        Post.user_id.in_(user_ids)
    ).order_by(
        Post.created_at.desc()
    ).all()

    result = []

    for post in posts:
        result.append(
            serialize_post(
                db=db,
                post=post,
                username=post.user.username,
                current_user_id=current_user.id
            )
        )

    return result

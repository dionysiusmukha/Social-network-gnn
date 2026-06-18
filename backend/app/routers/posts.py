from fastapi import APIRouter, Depends
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.like import Like
from app.models.post import Post
from app.models.user import User
from app.services.dependencies import get_current_user
from app.schemas.post import PostCreate, PostUpdate

router = APIRouter(
    prefix="/posts",
    tags=["Posts"]
)


def serialize_post(
        db: Session,
        post: Post,
        username: str,
        current_user_id: int | None = None
):
    likes_count = db.query(Like).filter(
        Like.post_id == post.id
    ).count()

    is_liked = False

    if current_user_id is not None:
        is_liked = db.query(Like).filter(
            Like.post_id == post.id,
            Like.user_id == current_user_id
        ).first() is not None

    return {
        "id": post.id,
        "user_id": post.user_id,
        "username": username,
        "text": post.text,
        "created_at": post.created_at,
        "likes_count": likes_count,
        "is_liked": is_liked
    }


@router.post("")
def create_post(
        post: PostCreate,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    db_post = Post(
        user_id=current_user.id,
        text=post.text
    )

    db.add(db_post)
    db.commit()
    db.refresh(db_post)

    return serialize_post(
        db=db,
        post=db_post,
        username=current_user.username,
        current_user_id=current_user.id
    )


@router.get("")
def get_posts(
        db: Session = Depends(get_db)
):
    posts = db.query(Post).join(
        User,
        Post.user_id == User.id
    ).order_by(
        Post.created_at.desc()
    ).all()

    result = []

    for post in posts:
        result.append(
            serialize_post(
                db=db,
                post=post,
                username=post.user.username
            )
        )

    return result


@router.post("/{post_id}/like")
def like_post(
        post_id: int,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    post = db.query(Post).filter(
        Post.id == post_id
    ).first()

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found"
        )

    existing_like = db.query(Like).filter(
        Like.user_id == current_user.id,
        Like.post_id == post_id
    ).first()

    if existing_like is None:
        db.add(
            Like(
                user_id=current_user.id,
                post_id=post_id
            )
        )
        db.commit()

    return serialize_post(
        db=db,
        post=post,
        username=post.user.username,
        current_user_id=current_user.id
    )


@router.delete("/{post_id}/like")
def unlike_post(
        post_id: int,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    post = db.query(Post).filter(
        Post.id == post_id
    ).first()

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found"
        )

    like = db.query(Like).filter(
        Like.user_id == current_user.id,
        Like.post_id == post_id
    ).first()

    if like is not None:
        db.delete(like)
        db.commit()

    return serialize_post(
        db=db,
        post=post,
        username=post.user.username,
        current_user_id=current_user.id
    )

@router.delete("/{post_id}")
def delete_post(
        post_id: int,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    post = db.query(Post).filter(
        Post.id == post_id
    ).first()

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found"
        )

    if post.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can delete only your own posts"
        )

    db.delete(post)
    db.commit()

    return {
        "message": "Post deleted",
        "post_id": post_id
    }


@router.put("/{post_id}")
def update_post(
        post_id: int,
        post_data: PostUpdate,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    post = db.query(Post).filter(
        Post.id == post_id
    ).first()

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found"
        )

    if post.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can edit only your own posts"
        )

    post.text = post_data.text

    db.commit()
    db.refresh(post)

    return serialize_post(
        db=db,
        post=post,
        username=current_user.username,
        current_user_id=current_user.id
    )

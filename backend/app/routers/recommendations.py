from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Annotated

from app.database import get_db
from app.models.recommendation import Recommendation
from app.models.user import User
from app.services.dependencies import get_current_user
from app.recommender.seed_recommendations import recalculate_recommendations
from app.models.follow import Follow
from app.models.like import Like
from app.models.post import Post

router = APIRouter(
    prefix="/recommendations",
    tags=["Recommendations"]
)


def parse_interests(interests: str | None) -> set[str]:
    if not interests:
        return set()

    return {
        item.strip().lower()
        for item in interests.split(",")
        if item.strip()
    }


def get_common_interests(user_a: User, user_b: User) -> list[str]:
    interests_a = parse_interests(user_a.interests)
    interests_b = parse_interests(user_b.interests)

    common = interests_a.intersection(interests_b)

    return sorted(common)


def get_interest_score(user_a: User, user_b: User) -> float:
    interests_a = parse_interests(user_a.interests)
    interests_b = parse_interests(user_b.interests)

    if not interests_a or not interests_b:
        return 0.0

    union = interests_a.union(interests_b)
    common = interests_a.intersection(interests_b)

    return len(common) / len(union)


def get_activity_score(db: Session, user_id: int) -> float:
    posts_count = db.query(Post).filter(
        Post.user_id == user_id
    ).count()

    return min(posts_count / 10, 1.0)


def get_liked_author_ids(db: Session, user_id: int) -> set[int]:
    rows = db.query(Post.user_id).join(
        Like,
        Like.post_id == Post.id
    ).filter(
        Like.user_id == user_id,
        Post.user_id != user_id
    ).distinct().all()

    return {
        item[0]
        for item in rows
    }


def get_like_score(db: Session, user_a_id: int, user_b_id: int) -> float:
    direct_likes_count = db.query(Like).join(
        Post,
        Like.post_id == Post.id
    ).filter(
        Like.user_id == user_a_id,
        Post.user_id == user_b_id
    ).count()

    direct_score = min(direct_likes_count / 3, 1.0)

    liked_authors_a = get_liked_author_ids(
        db=db,
        user_id=user_a_id
    )
    liked_authors_b = get_liked_author_ids(
        db=db,
        user_id=user_b_id
    )

    if not liked_authors_a or not liked_authors_b:
        similarity_score = 0.0
    else:
        common_authors = liked_authors_a.intersection(liked_authors_b)
        all_authors = liked_authors_a.union(liked_authors_b)
        similarity_score = len(common_authors) / len(all_authors)

    return max(direct_score, similarity_score)


def get_recommendation_rank_key(item: dict):
    return (
        item["graph_score"],
        item["like_score"]
    )


def build_explanation(
        common_interests: list[str],
        common_connections_count: int,
        like_score: float,
        final_score: float
) -> str:
    if common_interests:
        readable = ", ".join(common_interests[:3])
        return f"Общие интересы: {readable}"

    if like_score >= 0.4:
        return "Похожая активность по лайкам"

    if common_connections_count > 0:
        return f"У вас {common_connections_count} общих подписок"

    if final_score >= 0.5:
        return "Рекомендован моделью по скрытым связям в графе"

    return "Пользователь активен в социальной сети"


@router.get("")
def get_recommendations(
        limit: Annotated[int | None, Query(ge=1, le=50)] = None,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user)
):
    recommendations = db.query(
        Recommendation,
        User
    ).join(
        User,
        Recommendation.recommended_user_id == User.id
    ).filter(
        Recommendation.user_id == current_user.id,
        User.bio.isnot(None),
        User.interests.isnot(None)
    ).order_by(
        Recommendation.score.desc()
    ).all()

    result = []

    current_following = db.query(Follow.followee_id).filter(
        Follow.follower_id == current_user.id
    ).all()

    current_set = {
        item[0]
        for item in current_following
    }

    for rec, user in recommendations:
        target_following = db.query(Follow.followee_id).filter(
            Follow.follower_id == user.id
        ).all()

        target_set = {
            item[0]
            for item in target_following
        }

        common_connections_count = len(
            current_set.intersection(target_set)
        )

        common_interests = get_common_interests(
            current_user,
            user
        )

        interest_score = get_interest_score(
            current_user,
            user
        )

        activity_score = get_activity_score(
            db,
            user.id
        )

        like_score = get_like_score(
            db=db,
            user_a_id=current_user.id,
            user_b_id=user.id
        )

        graph_score = rec.score

        final_score = graph_score

        explanation = build_explanation(
            common_interests=common_interests,
            common_connections_count=common_connections_count,
            like_score=like_score,
            final_score=final_score
        )

        result.append({
            "user_id": rec.user_id,
            "recommended_user_id": rec.recommended_user_id,
            "username": user.username,
            "email": user.email,
            "bio": user.bio,
            "interests": user.interests,
            "score": round(final_score, 4),
            "graph_score": round(graph_score, 4),
            "interest_score": round(interest_score, 4),
            "like_score": round(like_score, 4),
            "activity_score": round(activity_score, 4),
            "common_connections_count": common_connections_count,
            "common_interests": common_interests,
            "explanation": explanation
        })

    # The displayed score stays the pure GNN score. Likes only rerank
    # candidates when the model gives close or equal scores.
    result.sort(
        key=get_recommendation_rank_key,
        reverse=True
    )

    if limit is not None:
        return result[:limit]

    return result

@router.post("/recalculate")
def recalculate(
        current_user: User = Depends(get_current_user)
):
    count = recalculate_recommendations()

    return {
        "message": "Recommendations recalculated",
        "created_count": count
    }

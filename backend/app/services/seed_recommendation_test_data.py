import argparse
import random

from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.follow import Follow
from app.models.like import Like
from app.models.post import Post
from app.models.user import User
from app.recommender.seed_recommendations import recalculate_recommendations
from app.services.auth import hash_password


GROUPS = [
    {
        "key": "ml",
        "label": "Machine Learning",
        "interests": "Python, Machine Learning, GNN, RecSys, Data Science",
        "bio": "ML engineer. Работает с графами, эмбеддингами и рекомендациями.",
        "posts": [
            "Сравниваю GraphSAGE и Adamic-Adar на социальном графе.",
            "Проверяю, как link prediction ранжирует новых кандидатов.",
            "Добавил новые признаки пользователей для рекомендательной модели.",
        ],
    },
    {
        "key": "backend",
        "label": "Backend",
        "interests": "Python, FastAPI, PostgreSQL, Docker, Backend",
        "bio": "Backend developer. Проектирует API, базы данных и сервисы.",
        "posts": [
            "Оптимизировал запросы к PostgreSQL для ленты.",
            "Разобрался с JWT и зависимостями FastAPI.",
            "Пишу сервис пересчета рекомендаций.",
        ],
    },
    {
        "key": "frontend",
        "label": "Frontend",
        "interests": "Vue, JavaScript, CSS, UI, Frontend",
        "bio": "Frontend developer. Делает интерфейсы и клиентскую логику.",
        "posts": [
            "Собираю экран рекомендаций на Vue.",
            "Навел порядок в состояниях загрузки и пустой выдачи.",
            "Дорабатываю карточки пользователей и кнопки подписки.",
        ],
    },
    {
        "key": "data",
        "label": "Data",
        "interests": "SQL, Pandas, Analytics, Visualization, Data",
        "bio": "Data analyst. Анализирует метрики, графики и поведение пользователей.",
        "posts": [
            "Считаю распределение степеней в социальном графе.",
            "Собрал отчет по активности пользователей.",
            "Проверяю качество рекомендаций по группам интересов.",
        ],
    },
    {
        "key": "devops",
        "label": "DevOps",
        "interests": "Linux, Docker, Networking, CI/CD, Monitoring",
        "bio": "DevOps engineer. Настраивает окружения, контейнеры и мониторинг.",
        "posts": [
            "Поднимаю окружение для backend и PostgreSQL.",
            "Добавил проверку health endpoint в pipeline.",
            "Настроил логи для фоновых задач.",
        ],
    },
]

TEST_EMAIL_DOMAIN = "followme-recsys.dev"


def parse_args():
    parser = argparse.ArgumentParser(
        description="Create synthetic users/follows for recommendation testing."
    )

    parser.add_argument(
        "--users",
        type=int,
        default=120,
        help="How many synthetic users to create or update."
    )
    parser.add_argument(
        "--posts-per-user",
        type=int,
        default=3,
        help="How many posts each synthetic user should have."
    )
    parser.add_argument(
        "--intra-follows",
        type=int,
        default=8,
        help="Outgoing follows inside the same interest group."
    )
    parser.add_argument(
        "--inter-follows",
        type=int,
        default=2,
        help="Outgoing follows to users from other groups."
    )
    parser.add_argument(
        "--likes-per-user",
        type=int,
        default=12,
        help="How many post likes each synthetic user should create."
    )
    parser.add_argument(
        "--password",
        default="123456",
        help="Password for created synthetic users."
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for repeatable graph generation."
    )
    parser.add_argument(
        "--recalculate",
        action="store_true",
        help="Recalculate GNN recommendations after seeding."
    )

    return parser.parse_args()


def make_username(index: int, group_key: str) -> str:
    return f"test_{group_key}_{index:03d}"


def get_or_create_users(
        db: Session,
        total_users: int,
        password_hash: str
) -> tuple[list[User], int]:
    users = []
    created = 0

    for index in range(total_users):
        group = GROUPS[index % len(GROUPS)]
        username = make_username(index + 1, group["key"])

        user = db.query(User).filter(
            User.username == username
        ).first()

        if user is None:
            user = User(
                username=username,
                email=f"{username}@{TEST_EMAIL_DOMAIN}",
                password_hash=password_hash
            )
            db.add(user)
            created += 1

        user.email = f"{username}@{TEST_EMAIL_DOMAIN}"
        user.bio = f"{group['bio']} Тестовый профиль #{index + 1}."
        user.interests = group["interests"]

        users.append(user)

    db.commit()

    for user in users:
        db.refresh(user)

    return users, created


def ensure_posts(
        db: Session,
        users: list[User],
        posts_per_user: int,
        rng: random.Random
) -> int:
    created = 0

    for user in users:
        existing_count = db.query(Post).filter(
            Post.user_id == user.id
        ).count()

        missing_count = max(posts_per_user - existing_count, 0)

        if missing_count == 0:
            continue

        group = group_for_username(user.username)
        post_templates = group["posts"]

        for _ in range(missing_count):
            text = rng.choice(post_templates)
            db.add(
                Post(
                    user_id=user.id,
                    text=f"{text} [{user.username}]"
                )
            )
            created += 1

    db.commit()

    return created


def group_for_username(username: str) -> dict:
    for group in GROUPS:
        if f"_{group['key']}_" in username:
            return group

    return GROUPS[0]


def choose_targets(
        source: User,
        same_group_users: list[User],
        other_group_users: list[User],
        intra_count: int,
        inter_count: int,
        rng: random.Random
) -> list[User]:
    same_candidates = [
        user
        for user in same_group_users
        if user.id != source.id
    ]

    targets = []
    targets.extend(
        rng.sample(
            same_candidates,
            k=min(intra_count, len(same_candidates))
        )
    )
    targets.extend(
        rng.sample(
            other_group_users,
            k=min(inter_count, len(other_group_users))
        )
    )

    return targets


def ensure_follows(
        db: Session,
        users: list[User],
        intra_follows: int,
        inter_follows: int,
        rng: random.Random
) -> int:
    users_by_group = {
        group["key"]: []
        for group in GROUPS
    }

    for user in users:
        group = group_for_username(user.username)
        users_by_group[group["key"]].append(user)

    existing_pairs = {
        (follower_id, followee_id)
        for follower_id, followee_id in db.query(
            Follow.follower_id,
            Follow.followee_id
        ).all()
    }

    created = 0

    for user in users:
        group = group_for_username(user.username)
        same_group_users = users_by_group[group["key"]]
        other_group_users = [
            other_user
            for other_group_key, group_users in users_by_group.items()
            if other_group_key != group["key"]
            for other_user in group_users
        ]

        targets = choose_targets(
            source=user,
            same_group_users=same_group_users,
            other_group_users=other_group_users,
            intra_count=intra_follows,
            inter_count=inter_follows,
            rng=rng
        )

        for target in targets:
            pair = (user.id, target.id)

            if pair in existing_pairs:
                continue

            db.add(
                Follow(
                    follower_id=user.id,
                    followee_id=target.id
                )
            )
            existing_pairs.add(pair)
            created += 1

    db.commit()

    return created


def ensure_likes(
        db: Session,
        users: list[User],
        likes_per_user: int,
        rng: random.Random
) -> int:
    posts = db.query(Post).all()

    posts_by_group = {
        group["key"]: []
        for group in GROUPS
    }

    for post in posts:
        author = db.query(User).filter(
            User.id == post.user_id
        ).first()

        if author is None:
            continue

        group = group_for_username(author.username)
        posts_by_group[group["key"]].append(post)

    existing_pairs = {
        (user_id, post_id)
        for user_id, post_id in db.query(
            Like.user_id,
            Like.post_id
        ).all()
    }

    created = 0

    for user in users:
        group = group_for_username(user.username)

        same_group_posts = [
            post
            for post in posts_by_group[group["key"]]
            if post.user_id != user.id
        ]
        other_group_posts = [
            post
            for group_key, group_posts in posts_by_group.items()
            if group_key != group["key"]
            for post in group_posts
        ]

        same_group_target_count = max(
            int(likes_per_user * 0.75),
            0
        )
        other_group_target_count = max(
            likes_per_user - same_group_target_count,
            0
        )

        targets = []
        targets.extend(
            rng.sample(
                same_group_posts,
                k=min(same_group_target_count, len(same_group_posts))
            )
        )
        targets.extend(
            rng.sample(
                other_group_posts,
                k=min(other_group_target_count, len(other_group_posts))
            )
        )

        for post in targets:
            pair = (user.id, post.id)

            if pair in existing_pairs:
                continue

            db.add(
                Like(
                    user_id=user.id,
                    post_id=post.id
                )
            )
            existing_pairs.add(pair)
            created += 1

    db.commit()

    return created


def print_summary(
        users: list[User],
        created_users: int,
        created_posts: int,
        created_follows: int,
        created_likes: int,
        recommendations_count: int | None,
        password: str
):
    print("Synthetic recommendation test data ready")
    print(f"Users in test cohort: {len(users)}")
    print(f"Created users: {created_users}")
    print(f"Created posts: {created_posts}")
    print(f"Created follows: {created_follows}")
    print(f"Created likes: {created_likes}")

    if recommendations_count is not None:
        print(f"Recommendations recalculated: {recommendations_count}")

    print(f"Synthetic login password: {password}")


def main():
    args = parse_args()
    post_rng = random.Random(args.seed)
    follow_rng = random.Random(args.seed + 1)
    like_rng = random.Random(args.seed + 2)

    db = SessionLocal()

    try:
        password_hash = hash_password(args.password)

        users, created_users = get_or_create_users(
            db=db,
            total_users=args.users,
            password_hash=password_hash
        )
        created_posts = ensure_posts(
            db=db,
            users=users,
            posts_per_user=args.posts_per_user,
            rng=post_rng
        )
        created_follows = ensure_follows(
            db=db,
            users=users,
            intra_follows=args.intra_follows,
            inter_follows=args.inter_follows,
            rng=follow_rng
        )
        created_likes = ensure_likes(
            db=db,
            users=users,
            likes_per_user=args.likes_per_user,
            rng=like_rng
        )

        recommendations_count = None

        if args.recalculate:
            recommendations_count = recalculate_recommendations()

        print_summary(
            users=users,
            created_users=created_users,
            created_posts=created_posts,
            created_follows=created_follows,
            created_likes=created_likes,
            recommendations_count=recommendations_count,
            password=args.password
        )

    finally:
        db.close()


if __name__ == "__main__":
    main()

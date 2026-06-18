from random import sample, seed

from app.database import SessionLocal
from app.models.user import User
from app.models.post import Post
from app.models.follow import Follow
from app.services.auth import hash_password
from app.recommender.seed_recommendations import recalculate_recommendations

seed(42)


USERS = [
    ("alex_dev", "alex@example.com"),
    ("maria_ai", "maria@example.com"),
    ("nikita_py", "nikita@example.com"),
    ("olga_design", "olga@example.com"),
    ("ivan_data", "ivan@example.com"),
    ("katya_ml", "katya@example.com"),
    ("sergey_web", "sergey@example.com"),
    ("anna_graph", "anna@example.com"),
    ("max_backend", "max@example.com"),
    ("lena_vue", "lena@example.com"),
    ("egor_linux", "egor@example.com"),
    ("dasha_recsys", "dasha@example.com"),
]


POSTS = [
    "Сегодня разбирался с GraphSAGE и link prediction.",
    "FastAPI оказался удобнее, чем я ожидал.",
    "Vue Router наконец-то заработал нормально.",
    "Построила граф социальной сети для эксперимента.",
    "PostgreSQL снова доказал, что права доступа — отдельная форма искусства.",
    "Изучаю рекомендательные системы и метрики AUC/AP.",
    "Добавил JWT-авторизацию в проект.",
    "Пробую визуализировать ego-сеть через NetworkX.",
    "Пишу диплом и делаю вид, что всё под контролем.",
    "Сравнил GraphSAGE с Common Neighbors и Adamic-Adar.",
]


def create_users(db):
    created_users = []

    for username, email in USERS:
        existing = db.query(User).filter(
            User.email == email
        ).first()

        if existing:
            created_users.append(existing)
            continue

        user = User(
            username=username,
            email=email,
            password_hash=hash_password("123456")
        )

        db.add(user)
        db.commit()
        db.refresh(user)

        created_users.append(user)

    return created_users


def create_posts(db, users):
    for user in users:
        existing_posts = db.query(Post).filter(
            Post.user_id == user.id
        ).count()

        if existing_posts > 0:
            continue

        user_posts = sample(POSTS, 3)

        for text in user_posts:
            post = Post(
                user_id=user.id,
                text=text
            )

            db.add(post)

    db.commit()


def create_follows(db, users):
    existing_count = db.query(Follow).count()

    if existing_count > 10:
        print("Follows already exist, skipping follow seeding")
        return

    user_ids = [user.id for user in users]

    follow_pairs = [
        ("alex_dev", "maria_ai"),
        ("alex_dev", "nikita_py"),
        ("alex_dev", "katya_ml"),

        ("maria_ai", "katya_ml"),
        ("maria_ai", "anna_graph"),
        ("maria_ai", "dasha_recsys"),

        ("nikita_py", "alex_dev"),
        ("nikita_py", "sergey_web"),
        ("nikita_py", "max_backend"),

        ("olga_design", "lena_vue"),
        ("olga_design", "sergey_web"),

        ("ivan_data", "katya_ml"),
        ("ivan_data", "anna_graph"),
        ("ivan_data", "dasha_recsys"),

        ("katya_ml", "maria_ai"),
        ("katya_ml", "anna_graph"),
        ("katya_ml", "dasha_recsys"),

        ("sergey_web", "max_backend"),
        ("sergey_web", "lena_vue"),

        ("anna_graph", "dasha_recsys"),
        ("anna_graph", "ivan_data"),

        ("max_backend", "sergey_web"),
        ("max_backend", "nikita_py"),

        ("lena_vue", "olga_design"),
        ("lena_vue", "sergey_web"),

        ("egor_linux", "alex_dev"),
        ("egor_linux", "nikita_py"),
        ("egor_linux", "max_backend"),

        ("dasha_recsys", "anna_graph"),
        ("dasha_recsys", "katya_ml"),
        ("dasha_recsys", "ivan_data"),
    ]

    users_by_name = {
        user.username: user
        for user in users
    }

    for follower_name, followee_name in follow_pairs:
        follower = users_by_name[follower_name]
        followee = users_by_name[followee_name]

        exists = db.query(Follow).filter(
            Follow.follower_id == follower.id,
            Follow.followee_id == followee.id
        ).first()

        if exists:
            continue

        follow = Follow(
            follower_id=follower.id,
            followee_id=followee.id
        )

        db.add(follow)

    db.commit()


def main():
    db = SessionLocal()

    try:
        users = create_users(db)
        create_posts(db, users)
        create_follows(db, users)

        count = recalculate_recommendations()

        print("Demo data created")
        print(f"Users: {len(users)}")
        print(f"Recommendations recalculated: {count}")
        print("Default password for demo users: 123456")

    finally:
        db.close()


if __name__ == "__main__":
    main()
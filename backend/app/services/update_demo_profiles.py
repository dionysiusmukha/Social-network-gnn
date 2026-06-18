from app.database import SessionLocal
from app.models.user import User
from app.recommender.seed_recommendations import recalculate_recommendations


DEMO_PROFILES = {
    "alex_dev": {
        "bio": "Backend developer. Разрабатывает API на FastAPI и работает с PostgreSQL.",
        "interests": "Python, FastAPI, PostgreSQL, Backend"
    },
    "maria_ai": {
        "bio": "ML engineer. Интересуется машинным обучением и анализом данных.",
        "interests": "Python, Machine Learning, AI, Data Science"
    },
    "nikita_py": {
        "bio": "Python developer. Пишет сервисы, автоматизирует задачи и изучает backend.",
        "interests": "Python, Django, FastAPI, Automation"
    },
    "olga_design": {
        "bio": "UI/UX designer. Проектирует интерфейсы и пользовательские сценарии.",
        "interests": "UI, UX, Design, Figma"
    },
    "ivan_data": {
        "bio": "Data analyst. Работает с данными, графиками и метриками.",
        "interests": "Data Analysis, Pandas, SQL, Visualization"
    },
    "katya_ml": {
        "bio": "Machine Learning enthusiast. Изучает нейронные сети и рекомендательные системы.",
        "interests": "Machine Learning, Neural Networks, RecSys, Python"
    },
    "sergey_web": {
        "bio": "Web developer. Делает frontend и backend для веб-приложений.",
        "interests": "Web, JavaScript, Vue, FastAPI"
    },
    "anna_graph": {
        "bio": "Graph ML researcher. Изучает графовые нейронные сети и социальные графы.",
        "interests": "GraphSAGE, GNN, NetworkX, RecSys"
    },
    "max_backend": {
        "bio": "Backend engineer. Проектирует серверную архитектуру и базы данных.",
        "interests": "Backend, PostgreSQL, Docker, FastAPI"
    },
    "lena_vue": {
        "bio": "Frontend developer. Разрабатывает интерфейсы на Vue.",
        "interests": "Vue, JavaScript, CSS, Frontend"
    },
    "egor_linux": {
        "bio": "Linux user. Настраивает Ubuntu, сети и окружение разработки.",
        "interests": "Linux, Ubuntu, Networking, DevOps"
    },
    "dasha_recsys": {
        "bio": "RecSys developer. Изучает рекомендательные системы и link prediction.",
        "interests": "RecSys, GraphSAGE, Link Prediction, Python"
    },
}


def main():
    db = SessionLocal()

    try:
        updated = 0

        for username, profile in DEMO_PROFILES.items():
            user = db.query(User).filter(
                User.username == username
            ).first()

            if not user:
                print(f"User not found: {username}")
                continue

            user.bio = profile["bio"]
            user.interests = profile["interests"]

            updated += 1

        db.commit()

        recommendations_count = recalculate_recommendations()

        print(f"Updated profiles: {updated}")
        print(f"Recommendations recalculated: {recommendations_count}")

    finally:
        db.close()


if __name__ == "__main__":
    main()
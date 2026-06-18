from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine
from app import models

from app.routers.auth import router as auth_router
from app.routers.posts import router as posts_router
from app.routers.follows import router as follows_router
from app.routers.feed import router as feed_router
from app.routers.users import router as users_router
from app.routers.recommendations import router as recommendations_router

Base.metadata.create_all(bind=engine)


app = FastAPI(
    title="Social GNN Recommender API",
    description="Backend for social network with GNN-based friend recommendations",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(auth_router)
app.include_router(posts_router)
app.include_router(follows_router)
app.include_router(feed_router)
app.include_router(users_router)
app.include_router(recommendations_router)

@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "message": "API OK",
    }


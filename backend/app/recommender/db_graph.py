import networkx as nx
import numpy as np
import torch
from sqlalchemy import distinct, func
from sqlalchemy.orm import Session
from torch_geometric.data import Data

from app.models.follow import Follow
from app.models.like import Like
from app.models.post import Post
from app.models.user import User
from app.recommender.graph_data import (
    build_node_mapping,
    create_edge_index,
    create_structural_features,
)


BEHAVIOR_FEATURE_NAMES = [
    "posts_count",
    "likes_given_count",
    "likes_received_count",
    "liked_authors_count",
    "avg_likes_per_post",
]

DB_FEATURE_NAMES = [
    "degree",
    "clustering",
    "pagerank",
    *BEHAVIOR_FEATURE_NAMES,
]


def build_user_graph(db: Session) -> nx.Graph:
    user_ids = [
        item[0]
        for item in db.query(User.id).order_by(User.id).all()
    ]

    graph = nx.Graph()
    graph.add_nodes_from(user_ids)

    follows = db.query(
        Follow.follower_id,
        Follow.followee_id
    ).all()

    known_user_ids = set(user_ids)

    graph.add_edges_from(
        (follower_id, followee_id)
        for follower_id, followee_id in follows
        if follower_id in known_user_ids and followee_id in known_user_ids
    )

    return graph


def _normalize(values: dict[int, float], node_id: int) -> float:
    max_value = max(values.values(), default=0)

    if max_value <= 0:
        return 0.0

    return values.get(node_id, 0.0) / max_value


def _count_by_user(rows) -> dict[int, int]:
    return {
        user_id: count
        for user_id, count in rows
    }


def create_behavior_features(db: Session, node_mapping: dict[int, int]) -> torch.Tensor:
    posts_count = _count_by_user(
        db.query(
            Post.user_id,
            func.count(Post.id)
        ).group_by(
            Post.user_id
        ).all()
    )

    likes_given_count = _count_by_user(
        db.query(
            Like.user_id,
            func.count(Like.id)
        ).group_by(
            Like.user_id
        ).all()
    )

    likes_received_count = _count_by_user(
        db.query(
            Post.user_id,
            func.count(Like.id)
        ).join(
            Like,
            Like.post_id == Post.id
        ).group_by(
            Post.user_id
        ).all()
    )

    liked_authors_count = _count_by_user(
        db.query(
            Like.user_id,
            func.count(distinct(Post.user_id))
        ).join(
            Post,
            Like.post_id == Post.id
        ).filter(
            Like.user_id != Post.user_id
        ).group_by(
            Like.user_id
        ).all()
    )

    avg_likes_per_post = {}

    for node_id in node_mapping:
        post_count = posts_count.get(node_id, 0)

        if post_count == 0:
            avg_likes_per_post[node_id] = 0.0
        else:
            avg_likes_per_post[node_id] = (
                likes_received_count.get(node_id, 0) / post_count
            )

    features = np.zeros(
        (len(node_mapping), len(BEHAVIOR_FEATURE_NAMES)),
        dtype=np.float32
    )

    for node_id, index in node_mapping.items():
        features[index] = [
            _normalize(posts_count, node_id),
            _normalize(likes_given_count, node_id),
            _normalize(likes_received_count, node_id),
            _normalize(liked_authors_count, node_id),
            _normalize(avg_likes_per_post, node_id),
        ]

    return torch.tensor(features, dtype=torch.float)


def graph_to_db_pyg_data(db: Session, graph: nx.Graph) -> tuple[Data, dict[int, int]]:
    node_mapping = build_node_mapping(graph)

    structural_features = create_structural_features(
        graph,
        node_mapping
    )
    behavior_features = create_behavior_features(
        db,
        node_mapping
    )

    x = torch.cat(
        [
            structural_features,
            behavior_features
        ],
        dim=1
    )

    edge_index = create_edge_index(
        graph,
        node_mapping
    )

    return Data(
        x=x,
        edge_index=edge_index
    ), node_mapping

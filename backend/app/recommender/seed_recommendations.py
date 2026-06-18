import os
from pathlib import Path

from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.recommendation import Recommendation
from app.models.user import User


MODEL_PATH = Path(__file__).with_name("model.pt")
DB_MODEL_PATH = Path(__file__).with_name("model_db.pt")
USE_DB_MODEL_ENV = "USE_DB_GNN_MODEL"


def should_use_db_model() -> bool:
    return os.getenv(
        USE_DB_MODEL_ENV,
        ""
    ).lower() in {
        "1",
        "true",
        "yes",
        "on"
    }


def _load_ml_dependencies():
    try:
        import torch

        from app.recommender.db_graph import build_user_graph, graph_to_db_pyg_data
        from app.recommender.graph_data import graph_to_pyg_data
        from app.recommender.model import GraphSAGEModel
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "GNN dependencies are not installed. "
            "Install torch, torch-geometric, networkx, numpy and scikit-learn."
        ) from exc

    return torch, build_user_graph, graph_to_db_pyg_data, graph_to_pyg_data, GraphSAGEModel


def _load_model(model_path: Path, in_channels: int, device, torch, GraphSAGEModel):
    if not model_path.exists():
        raise RuntimeError(f"GNN checkpoint not found: {model_path}")

    checkpoint = torch.load(
        model_path,
        map_location=device
    )

    if checkpoint["in_channels"] != in_channels:
        raise RuntimeError(
            "GNN checkpoint input size does not match graph features: "
            f"{checkpoint['in_channels']} != {in_channels}"
        )

    model = GraphSAGEModel(
        in_channels=checkpoint["in_channels"],
        hidden_channels=checkpoint["hidden_channels"]
    )

    model.load_state_dict(checkpoint["model_state_dict"])
    model.to(device)
    model.eval()

    return model


def _score_candidates(
        model,
        node_mapping: dict[int, int],
        source_user_id: int,
        candidate_user_ids: list[int],
        node_embeddings,
        torch,
        device
) -> list[tuple[int, float]]:
    if not candidate_user_ids:
        return []

    source_idx = node_mapping[source_user_id]
    candidate_indices = [
        node_mapping[candidate_id]
        for candidate_id in candidate_user_ids
    ]

    edge_label_index = torch.tensor(
        [
            [source_idx] * len(candidate_indices),
            candidate_indices
        ],
        dtype=torch.long,
        device=device
    )

    logits = model.predictor(
        node_embeddings,
        edge_label_index
    )

    scores = logits.detach().cpu().tolist()

    return list(zip(candidate_user_ids, scores))


def _calibrate_top_scores(
        ranked_candidates: list[tuple[int, float]],
        top_k: int
) -> list[tuple[int, float]]:
    top_candidates = ranked_candidates[:top_k]

    if not top_candidates:
        return []

    top_raw_scores = [
        score
        for _, score in top_candidates
    ]

    if len(top_raw_scores) <= 1:
        return [
            (candidate_id, 0.75)
            for candidate_id, _ in top_candidates
        ]

    min_raw_score = min(top_raw_scores)
    max_raw_score = max(top_raw_scores)
    raw_range = max_raw_score - min_raw_score

    if raw_range <= 0.000001:
        return [
            (candidate_id, 0.75)
            for candidate_id, _ in top_candidates
        ]

    max_display_score = min(
        0.95,
        0.75 + raw_range * 5
    )
    min_display_score = max(
        0.55,
        max_display_score - 0.25
    )

    calibrated = []

    for candidate_id, raw_score in top_candidates:
        relative_score = (raw_score - min_raw_score) / raw_range
        display_score = (
            min_display_score +
            (max_display_score - min_display_score) * relative_score
        )

        calibrated.append(
            (
                candidate_id,
                display_score
            )
        )

    return calibrated


def _build_recommendation_rows(
        db: Session,
        top_k: int,
        model_path: Path
) -> list[Recommendation]:
    (
        torch,
        build_user_graph,
        graph_to_db_pyg_data,
        graph_to_pyg_data,
        GraphSAGEModel
    ) = _load_ml_dependencies()

    users = db.query(User).order_by(User.id).all()

    if not users:
        return []

    user_ids = [
        user.id
        for user in users
    ]

    eligible_candidate_ids = {
        user.id
        for user in users
        if user.bio is not None and user.interests is not None
    }

    graph = build_user_graph(db)

    if model_path == DB_MODEL_PATH:
        data, node_mapping = graph_to_db_pyg_data(
            db=db,
            graph=graph
        )
    else:
        data, node_mapping = graph_to_pyg_data(graph)

    device = torch.device(
        "cuda" if torch.cuda.is_available() else "cpu"
    )

    model = _load_model(
        model_path=model_path,
        in_channels=data.x.shape[1],
        device=device,
        torch=torch,
        GraphSAGEModel=GraphSAGEModel
    )

    data = data.to(device)

    with torch.no_grad():
        node_embeddings = model.encoder(
            data.x,
            data.edge_index
        )

        rows = []

        for user in users:
            if user.id not in node_mapping:
                continue

            connected_ids = set(graph.neighbors(user.id))
            connected_ids.add(user.id)

            candidate_user_ids = [
                candidate_id
                for candidate_id in user_ids
                if (
                    candidate_id in eligible_candidate_ids
                    and candidate_id not in connected_ids
                )
            ]

            scored_candidates = _score_candidates(
                model=model,
                node_mapping=node_mapping,
                source_user_id=user.id,
                candidate_user_ids=candidate_user_ids,
                node_embeddings=node_embeddings,
                torch=torch,
                device=device
            )

            ranked_candidates = sorted(
                scored_candidates,
                key=lambda item: item[1],
                reverse=True
            )

            top_candidates = _calibrate_top_scores(
                ranked_candidates=ranked_candidates,
                top_k=top_k
            )

            for recommended_user_id, score in top_candidates:
                rows.append(
                    Recommendation(
                        user_id=user.id,
                        recommended_user_id=recommended_user_id,
                        score=float(score)
                    )
                )

    return rows


def recalculate_recommendations(top_k: int = 20):
    db = SessionLocal()

    try:
        model_path = (
            DB_MODEL_PATH
            if should_use_db_model() and DB_MODEL_PATH.exists()
            else MODEL_PATH
        )

        recommendation_rows = _build_recommendation_rows(
            db=db,
            top_k=top_k,
            model_path=model_path
        )

        db.query(Recommendation).delete()

        for recommendation in recommendation_rows:
            db.add(recommendation)

        db.commit()

        return len(recommendation_rows)

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    count = recalculate_recommendations()
    print(f"Recommendations recalculated: {count}")

import argparse
import csv
from pathlib import Path

from app.database import SessionLocal
from app.models.user import User
from app.recommender.seed_recommendations import (
    DB_MODEL_PATH,
    MODEL_PATH,
    _calibrate_top_scores,
    _load_ml_dependencies,
    _load_model,
    _score_candidates,
    should_use_db_model,
)


DEFAULT_OUTPUT_PATH = Path("reports/metrics/original_model_scores.csv")


def parse_args():
    parser = argparse.ArgumentParser(
        description="Export raw model logits, sigmoid scores and display scores."
    )

    parser.add_argument(
        "--email",
        default=None,
        help="Export scores only for one user email."
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=20,
        help="How many top candidates to export per user."
    )
    parser.add_argument(
        "--output",
        default=str(DEFAULT_OUTPUT_PATH),
        help="CSV output path."
    )

    return parser.parse_args()


def get_model_path() -> Path:
    if should_use_db_model() and DB_MODEL_PATH.exists():
        return DB_MODEL_PATH

    return MODEL_PATH


def get_users(db, email: str | None) -> list[User]:
    query = db.query(User).order_by(User.id)

    if email:
        query = query.filter(
            User.email == email
        )

    return query.all()


def sigmoid(torch, value: float) -> float:
    tensor = torch.tensor(
        value,
        dtype=torch.float
    )

    return float(torch.sigmoid(tensor).item())


def build_rows(db, top_k: int, email: str | None):
    (
        torch,
        build_user_graph,
        graph_to_db_pyg_data,
        graph_to_pyg_data,
        GraphSAGEModel
    ) = _load_ml_dependencies()

    model_path = get_model_path()
    users = get_users(
        db=db,
        email=email
    )
    all_users = db.query(User).order_by(User.id).all()

    eligible_candidate_ids = {
        user.id
        for user in all_users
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

    rows = []

    with torch.no_grad():
        node_embeddings = model.encoder(
            data.x,
            data.edge_index
        )

        for user in users:
            if user.id not in node_mapping:
                continue

            connected_ids = set(graph.neighbors(user.id))
            connected_ids.add(user.id)

            candidate_user_ids = [
                candidate.id
                for candidate in all_users
                if (
                    candidate.id in eligible_candidate_ids
                    and candidate.id not in connected_ids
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
            calibrated_scores = dict(
                _calibrate_top_scores(
                    ranked_candidates=ranked_candidates,
                    top_k=top_k
                )
            )

            users_by_id = {
                candidate.id: candidate
                for candidate in all_users
            }

            for rank, (candidate_id, raw_logit) in enumerate(
                    ranked_candidates[:top_k],
                    start=1
            ):
                candidate = users_by_id[candidate_id]

                rows.append({
                    "user_id": user.id,
                    "username": user.username,
                    "user_email": user.email,
                    "rank": rank,
                    "recommended_user_id": candidate.id,
                    "recommended_username": candidate.username,
                    "recommended_email": candidate.email,
                    "raw_logit": raw_logit,
                    "sigmoid_score": sigmoid(
                        torch,
                        raw_logit
                    ),
                    "display_score": calibrated_scores[candidate_id],
                    "model_path": str(model_path),
                })

    return rows


def write_csv(rows: list[dict], output_path: Path):
    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    fieldnames = [
        "user_id",
        "username",
        "user_email",
        "rank",
        "recommended_user_id",
        "recommended_username",
        "recommended_email",
        "raw_logit",
        "sigmoid_score",
        "display_score",
        "model_path",
    ]

    with open(output_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )
        writer.writeheader()
        writer.writerows(rows)


def main():
    args = parse_args()
    output_path = Path(args.output)

    db = SessionLocal()

    try:
        rows = build_rows(
            db=db,
            top_k=args.top_k,
            email=args.email
        )
    finally:
        db.close()

    write_csv(
        rows=rows,
        output_path=output_path
    )

    print(f"Exported {len(rows)} rows to {output_path}")


if __name__ == "__main__":
    main()

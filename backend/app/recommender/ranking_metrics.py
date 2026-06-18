import csv
import math
from collections import defaultdict
from pathlib import Path

import torch

from app.recommender.build_graph import build_full_graph
from app.recommender.graph_data import graph_to_pyg_data
from app.recommender.model import GraphSAGEModel
from app.recommender.split_edges import split_for_link_prediction


MODEL_PATH = Path("app/recommender/model.pt")
OUTPUT_PATH = Path("reports/metrics/graphsage_ranking_metrics.csv")
DATASET_PATH = Path("../data/facebook")
RANDOM_SEED = 42
K_VALUES = [5, 10, 20]


def dcg_at_k(labels: list[float], k: int) -> float:
    return sum(
        label / math.log2(rank + 2)
        for rank, label in enumerate(labels[:k])
    )


def ndcg_at_k(sorted_labels: list[float], relevant_count: int, k: int) -> float:
    ideal_labels = [
        1.0
        for _ in range(min(relevant_count, k))
    ]
    ideal_dcg = dcg_at_k(
        labels=ideal_labels,
        k=k
    )

    if ideal_dcg == 0:
        return 0.0

    return dcg_at_k(
        labels=sorted_labels,
        k=k
    ) / ideal_dcg


def calculate_metrics_for_k(
        grouped_examples: dict[int, list[tuple[float, float]]],
        k: int
) -> dict[str, float | int]:
    precision_values = []
    recall_values = []
    ndcg_values = []
    candidate_counts = []
    relevant_counts = []

    for examples in grouped_examples.values():
        if len(examples) < k:
            continue

        relevant_count = int(
            sum(label for _, label in examples)
        )

        if relevant_count == 0:
            continue

        sorted_examples = sorted(
            examples,
            key=lambda item: item[0],
            reverse=True
        )
        sorted_labels = [
            label
            for _, label in sorted_examples
        ]
        hits_at_k = sum(sorted_labels[:k])

        precision_values.append(
            hits_at_k / k
        )
        recall_values.append(
            hits_at_k / relevant_count
        )
        ndcg_values.append(
            ndcg_at_k(
                sorted_labels=sorted_labels,
                relevant_count=relevant_count,
                k=k
            )
        )
        candidate_counts.append(
            len(examples)
        )
        relevant_counts.append(
            relevant_count
        )

    evaluated_users = len(precision_values)

    if evaluated_users == 0:
        return {
            "k": k,
            "evaluated_users": 0,
            "candidate_pairs": 0,
            "mean_relevant_pairs": 0.0,
            "precision_at_k": 0.0,
            "recall_at_k": 0.0,
            "ndcg_at_k": 0.0,
        }

    return {
        "k": k,
        "evaluated_users": evaluated_users,
        "candidate_pairs": sum(candidate_counts),
        "mean_relevant_pairs": sum(relevant_counts) / evaluated_users,
        "precision_at_k": sum(precision_values) / evaluated_users,
        "recall_at_k": sum(recall_values) / evaluated_users,
        "ndcg_at_k": sum(ndcg_values) / evaluated_users,
    }


@torch.no_grad()
def calculate_ranking_metrics() -> list[dict[str, float | int]]:
    torch.manual_seed(RANDOM_SEED)

    device = torch.device(
        "cuda" if torch.cuda.is_available() else "cpu"
    )

    graph = build_full_graph(DATASET_PATH)
    data, _ = graph_to_pyg_data(graph)
    _, _, test_data = split_for_link_prediction(data)

    checkpoint = torch.load(
        MODEL_PATH,
        map_location=device
    )

    model = GraphSAGEModel(
        in_channels=checkpoint["in_channels"],
        hidden_channels=checkpoint["hidden_channels"]
    ).to(device)

    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()

    test_data = test_data.to(device)
    logits = model(
        test_data.x,
        test_data.edge_index,
        test_data.edge_label_index
    )

    grouped_examples = defaultdict(list)
    sources = test_data.edge_label_index[0].detach().cpu().tolist()
    scores = logits.detach().cpu().tolist()
    labels = test_data.edge_label.detach().cpu().tolist()

    for source, score, label in zip(sources, scores, labels):
        grouped_examples[source].append(
            (
                float(score),
                float(label)
            )
        )

    rows = []

    for k in K_VALUES:
        row = calculate_metrics_for_k(
            grouped_examples=grouped_examples,
            k=k
        )
        row["random_seed"] = RANDOM_SEED
        rows.append(row)

    return rows


def write_metrics(rows: list[dict[str, float | int]]):
    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    fieldnames = [
        "random_seed",
        "k",
        "evaluated_users",
        "candidate_pairs",
        "mean_relevant_pairs",
        "precision_at_k",
        "recall_at_k",
        "ndcg_at_k",
    ]

    with open(OUTPUT_PATH, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )
        writer.writeheader()
        writer.writerows(rows)


def main():
    rows = calculate_ranking_metrics()
    write_metrics(rows)
    print(f"Ranking metrics saved to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()

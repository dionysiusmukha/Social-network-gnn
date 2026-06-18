import csv
from pathlib import Path

import torch
from torch import nn
from sklearn.metrics import average_precision_score, roc_auc_score

from app.recommender.build_graph import build_full_graph
from app.recommender.graph_data import graph_to_pyg_data
from app.recommender.model import GraphSAGEModel
from app.recommender.split_edges import split_for_link_prediction


MODEL_PATH = Path("app/recommender/model.pt")
OUTPUT_PATH = Path("reports/metrics/graphsage_split_metrics.csv")
DATASET_PATH = Path("../data/facebook")
RANDOM_SEED = 42


@torch.no_grad()
def evaluate_split(model, data, criterion, device) -> dict[str, float | int]:
    data = data.to(device)
    labels_tensor = data.edge_label.float()
    logits = model(
        data.x,
        data.edge_index,
        data.edge_label_index
    )
    probabilities = torch.sigmoid(logits)

    labels = labels_tensor.detach().cpu().numpy()
    scores = probabilities.detach().cpu().numpy()
    positive_count = int(labels_tensor.sum().item())
    total_count = int(labels_tensor.numel())
    negative_count = total_count - positive_count

    return {
        "pairs": total_count,
        "positive_pairs": positive_count,
        "negative_pairs": negative_count,
        "loss": float(criterion(logits, labels_tensor).item()),
        "auc": float(roc_auc_score(labels, scores)),
        "ap": float(average_precision_score(labels, scores)),
    }


@torch.no_grad()
def calculate_split_metrics() -> list[dict[str, float | int | str]]:
    torch.manual_seed(RANDOM_SEED)

    device = torch.device(
        "cuda" if torch.cuda.is_available() else "cpu"
    )

    graph = build_full_graph(str(DATASET_PATH))
    data, _ = graph_to_pyg_data(graph)
    train_data, val_data, test_data = split_for_link_prediction(data)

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

    criterion = nn.BCEWithLogitsLoss()
    rows = []

    for split_name, split_data in [
        ("train", train_data),
        ("validation", val_data),
        ("test", test_data),
    ]:
        row = evaluate_split(
            model=model,
            data=split_data,
            criterion=criterion,
            device=device
        )
        rows.append({
            "random_seed": RANDOM_SEED,
            "split": split_name,
            **row,
        })

    return rows


def write_metrics(rows: list[dict[str, float | int | str]]):
    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    fieldnames = [
        "random_seed",
        "split",
        "pairs",
        "positive_pairs",
        "negative_pairs",
        "loss",
        "auc",
        "ap",
    ]

    with open(OUTPUT_PATH, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )
        writer.writeheader()
        writer.writerows(rows)


def main():
    rows = calculate_split_metrics()
    write_metrics(rows)
    print(f"Split metrics saved to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()

import csv
from pathlib import Path

import torch
from torch import nn

from app.recommender.build_graph import build_full_graph
from app.recommender.graph_data import graph_to_pyg_data
from app.recommender.model import GraphSAGEModel
from app.recommender.split_edges import split_for_link_prediction


MODEL_PATH = Path("app/recommender/model.pt")
OUTPUT_PATH = Path("reports/metrics/graphsage_calibration_metrics.csv")
DATASET_PATH = Path("../data/facebook")
RANDOM_SEED = 42
BIN_COUNT = 10


def expected_calibration_error(
        labels: torch.Tensor,
        probabilities: torch.Tensor,
        bin_count: int
) -> float:
    ece = torch.tensor(0.0)
    total_count = labels.numel()

    for bin_index in range(bin_count):
        lower_bound = bin_index / bin_count
        upper_bound = (bin_index + 1) / bin_count

        if bin_index == bin_count - 1:
            in_bin = (
                (probabilities >= lower_bound) &
                (probabilities <= upper_bound)
            )
        else:
            in_bin = (
                (probabilities >= lower_bound) &
                (probabilities < upper_bound)
            )

        bin_count_value = in_bin.sum()

        if bin_count_value == 0:
            continue

        bin_labels = labels[in_bin]
        bin_probabilities = probabilities[in_bin]
        bin_accuracy = bin_labels.mean()
        bin_confidence = bin_probabilities.mean()
        bin_weight = bin_count_value / total_count

        ece += bin_weight * torch.abs(bin_accuracy - bin_confidence)

    return float(ece.item())


@torch.no_grad()
def calculate_metrics() -> dict[str, float | int]:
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
    labels = test_data.edge_label.float()
    logits = model(
        test_data.x,
        test_data.edge_index,
        test_data.edge_label_index
    )
    probabilities = torch.sigmoid(logits)

    criterion = nn.BCEWithLogitsLoss()
    loss = criterion(
        logits,
        labels
    )
    brier_score = torch.mean(
        (probabilities - labels) ** 2
    )
    ece = expected_calibration_error(
        labels=labels,
        probabilities=probabilities,
        bin_count=BIN_COUNT
    )

    positive_count = int(labels.sum().item())
    total_count = int(labels.numel())
    negative_count = total_count - positive_count
    saturated_count = int(
        (probabilities >= 0.99).sum().item()
    )

    return {
        "random_seed": RANDOM_SEED,
        "bin_count": BIN_COUNT,
        "test_pairs": total_count,
        "positive_pairs": positive_count,
        "negative_pairs": negative_count,
        "test_loss": float(loss.item()),
        "brier_score": float(brier_score.item()),
        "ece": ece,
        "mean_probability": float(probabilities.mean().item()),
        "min_probability": float(probabilities.min().item()),
        "max_probability": float(probabilities.max().item()),
        "probability_std": float(probabilities.std(unbiased=False).item()),
        "saturated_probability_count": saturated_count,
        "saturated_probability_share": saturated_count / total_count,
    }


def write_metrics(metrics: dict[str, float | int]):
    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(OUTPUT_PATH, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=list(metrics.keys())
        )
        writer.writeheader()
        writer.writerow(metrics)


def main():
    metrics = calculate_metrics()
    write_metrics(metrics)
    print(f"Calibration metrics saved to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()

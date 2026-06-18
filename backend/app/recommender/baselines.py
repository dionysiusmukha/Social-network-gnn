import csv
from pathlib import Path

import networkx as nx
from sklearn.metrics import roc_auc_score, average_precision_score

from app.recommender.build_graph import build_full_graph


def get_positive_edges(graph):
    return list(graph.edges())


def get_negative_edges(graph, count):
    negative_edges = []

    for u, v in nx.non_edges(graph):
        negative_edges.append((u, v))

        if len(negative_edges) >= count:
            break

    return negative_edges


def common_neighbors_score(graph, u, v):
    return len(list(nx.common_neighbors(graph, u, v)))


def jaccard_scores(graph, edge_pairs):
    scores = {}

    for u, v, score in nx.jaccard_coefficient(graph, edge_pairs):
        scores[(u, v)] = score

    return scores


def adamic_adar_scores(graph, edge_pairs):
    scores = {}

    for u, v, score in nx.adamic_adar_index(graph, edge_pairs):
        scores[(u, v)] = score

    return scores


def evaluate_scores(labels, scores):
    auc = roc_auc_score(labels, scores)
    ap = average_precision_score(labels, scores)

    return auc, ap


def main():
    graph = build_full_graph("../data/facebook")

    print("Graph loaded")
    print("Nodes:", graph.number_of_nodes())
    print("Edges:", graph.number_of_edges())

    positive_edges = get_positive_edges(graph)
    negative_edges = get_negative_edges(
        graph,
        count=len(positive_edges)
    )

    edge_pairs = positive_edges + negative_edges
    labels = [1] * len(positive_edges) + [0] * len(negative_edges)

    print("Positive edges:", len(positive_edges))
    print("Negative edges:", len(negative_edges))

    results = []

    # Common Neighbors
    cn_scores = [
        common_neighbors_score(graph, u, v)
        for u, v in edge_pairs
    ]

    cn_auc, cn_ap = evaluate_scores(labels, cn_scores)

    results.append({
        "method": "Common Neighbors",
        "auc": cn_auc,
        "ap": cn_ap
    })

    print(f"Common Neighbors | AUC: {cn_auc:.4f} | AP: {cn_ap:.4f}")

    # Jaccard
    jaccard_dict = jaccard_scores(graph, edge_pairs)

    jaccard_values = [
        jaccard_dict.get((u, v), 0.0)
        for u, v in edge_pairs
    ]

    jaccard_auc, jaccard_ap = evaluate_scores(
        labels,
        jaccard_values
    )

    results.append({
        "method": "Jaccard Coefficient",
        "auc": jaccard_auc,
        "ap": jaccard_ap
    })

    print(f"Jaccard Coefficient | AUC: {jaccard_auc:.4f} | AP: {jaccard_ap:.4f}")

    # Adamic-Adar
    adamic_dict = adamic_adar_scores(graph, edge_pairs)

    adamic_values = [
        adamic_dict.get((u, v), 0.0)
        for u, v in edge_pairs
    ]

    adamic_auc, adamic_ap = evaluate_scores(
        labels,
        adamic_values
    )

    results.append({
        "method": "Adamic-Adar",
        "auc": adamic_auc,
        "ap": adamic_ap
    })

    print(f"Adamic-Adar | AUC: {adamic_auc:.4f} | AP: {adamic_ap:.4f}")

    output_dir = Path("reports/metrics")
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / "baseline_link_prediction_metrics.csv"

    with open(output_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["method", "auc", "ap"]
        )

        writer.writeheader()
        writer.writerows(results)

    print(f"\nSaved to {output_path}")


if __name__ == "__main__":
    main()
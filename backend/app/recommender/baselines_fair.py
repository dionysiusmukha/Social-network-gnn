import csv
import random
from pathlib import Path

import networkx as nx
from sklearn.metrics import roc_auc_score, average_precision_score

from app.recommender.build_graph import build_full_graph


RANDOM_SEED = 42


def split_edges(graph, test_ratio=0.2):
    random.seed(RANDOM_SEED)

    edges = list(graph.edges())
    random.shuffle(edges)

    test_size = int(len(edges) * test_ratio)

    test_pos_edges = edges[:test_size]
    train_edges = edges[test_size:]

    train_graph = nx.Graph()
    train_graph.add_nodes_from(graph.nodes())
    train_graph.add_edges_from(train_edges)

    return train_graph, test_pos_edges


def sample_hard_negative_edges(graph, count, min_common_neighbors=2):
    random.seed(RANDOM_SEED)

    negatives = []
    nodes = list(graph.nodes())

    existing_edges = set(
        tuple(sorted(edge))
        for edge in graph.edges()
    )

    attempts = 0
    max_attempts = count * 1000

    while len(negatives) < count and attempts < max_attempts:
        attempts += 1

        u = random.choice(nodes)
        v = random.choice(nodes)

        if u == v:
            continue

        edge = tuple(sorted((u, v)))

        if edge in existing_edges:
            continue

        common = len(list(nx.common_neighbors(graph, u, v)))

        if common < min_common_neighbors:
            continue

        negatives.append((u, v))
        existing_edges.add(edge)

    print(f"Hard negatives sampled: {len(negatives)}")

    return negatives


def common_neighbors_score(graph, u, v):
    if u not in graph or v not in graph:
        return 0

    return len(list(nx.common_neighbors(graph, u, v)))


def get_jaccard_scores(graph, edge_pairs):
    result = {}

    for u, v, score in nx.jaccard_coefficient(graph, edge_pairs):
        result[(u, v)] = score

    return result


def get_adamic_adar_scores(graph, edge_pairs):
    result = {}

    for u, v, score in nx.adamic_adar_index(graph, edge_pairs):
        result[(u, v)] = score

    return result


def evaluate_method(labels, scores):
    auc = roc_auc_score(labels, scores)
    ap = average_precision_score(labels, scores)

    return auc, ap


def main():
    graph = build_full_graph("../data/facebook")

    print("Full graph:")
    print("Nodes:", graph.number_of_nodes())
    print("Edges:", graph.number_of_edges())

    train_graph, test_pos_edges = split_edges(
        graph,
        test_ratio=0.2
    )

    test_neg_edges = sample_hard_negative_edges(
    train_graph,
    count=len(test_pos_edges),
    min_common_neighbors=2)

    edge_pairs = test_pos_edges + test_neg_edges
    labels = [1] * len(test_pos_edges) + [0] * len(test_neg_edges)

    print("\nTrain graph:")
    print("Nodes:", train_graph.number_of_nodes())
    print("Edges:", train_graph.number_of_edges())

    print("\nEvaluation pairs:")
    print("Positive:", len(test_pos_edges))
    print("Negative:", len(test_neg_edges))

    results = []

    # Common Neighbors
    cn_scores = [
        common_neighbors_score(train_graph, u, v)
        for u, v in edge_pairs
    ]

    cn_auc, cn_ap = evaluate_method(labels, cn_scores)

    results.append({
        "method": "Common Neighbors",
        "auc": cn_auc,
        "ap": cn_ap
    })

    print(
        f"Common Neighbors | "
        f"AUC: {cn_auc:.4f} | AP: {cn_ap:.4f}"
    )

    # Jaccard
    jaccard_dict = get_jaccard_scores(
        train_graph,
        edge_pairs
    )

    jaccard_scores = [
        jaccard_dict.get((u, v), 0.0)
        for u, v in edge_pairs
    ]

    jaccard_auc, jaccard_ap = evaluate_method(
        labels,
        jaccard_scores
    )

    results.append({
        "method": "Jaccard Coefficient",
        "auc": jaccard_auc,
        "ap": jaccard_ap
    })

    print(
        f"Jaccard Coefficient | "
        f"AUC: {jaccard_auc:.4f} | AP: {jaccard_ap:.4f}"
    )

    # Adamic-Adar
    adamic_dict = get_adamic_adar_scores(
        train_graph,
        edge_pairs
    )

    adamic_scores = [
        adamic_dict.get((u, v), 0.0)
        for u, v in edge_pairs
    ]

    adamic_auc, adamic_ap = evaluate_method(
        labels,
        adamic_scores
    )

    results.append({
        "method": "Adamic-Adar",
        "auc": adamic_auc,
        "ap": adamic_ap
    })

    print(
        f"Adamic-Adar | "
        f"AUC: {adamic_auc:.4f} | AP: {adamic_ap:.4f}"
    )

    output_dir = Path("reports/metrics")
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / "baseline_link_prediction_metrics_fair.csv"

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
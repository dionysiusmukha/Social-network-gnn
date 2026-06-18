import csv
from pathlib import Path

import networkx as nx

from app.recommender.build_graph import build_full_graph


DATASET_PATH = Path("../data/facebook")
OUTPUT_PATH = Path("reports/metrics/structural_node_features.csv")
SAMPLE_OUTPUT_PATH = Path("reports/metrics/structural_node_features_sample.csv")
SAMPLE_SIZE = 10


def build_feature_rows() -> list[dict[str, float | int]]:
    graph = build_full_graph(str(DATASET_PATH))
    degrees = dict(graph.degree())
    clustering = nx.clustering(graph)
    pagerank = nx.pagerank(graph)
    max_degree = max(degrees.values(), default=0)

    rows = []

    for node_id in sorted(graph.nodes()):
        raw_degree = degrees[node_id]
        normalized_degree = (
            raw_degree / max_degree
            if max_degree > 0
            else 0.0
        )

        rows.append({
            "node_id": node_id,
            "degree": raw_degree,
            "normalized_degree": normalized_degree,
            "clustering_coefficient": clustering[node_id],
            "pagerank": pagerank[node_id],
        })

    return rows


def write_rows(rows: list[dict[str, float | int]], output_path: Path):
    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    fieldnames = [
        "node_id",
        "degree",
        "normalized_degree",
        "clustering_coefficient",
        "pagerank",
    ]

    with open(output_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )
        writer.writeheader()
        writer.writerows(rows)


def main():
    rows = build_feature_rows()
    sample_rows = sorted(
        rows,
        key=lambda row: (
            row["degree"],
            row["pagerank"]
        ),
        reverse=True
    )[:SAMPLE_SIZE]

    write_rows(
        rows=rows,
        output_path=OUTPUT_PATH
    )
    write_rows(
        rows=sample_rows,
        output_path=SAMPLE_OUTPUT_PATH
    )

    print(f"Exported {len(rows)} rows to {OUTPUT_PATH}")
    print(f"Exported {len(sample_rows)} sample rows to {SAMPLE_OUTPUT_PATH}")


if __name__ == "__main__":
    main()

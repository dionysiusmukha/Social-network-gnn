from pathlib import Path


def read_edges(path: Path) -> list[tuple[int, int]]:
    edges = []

    with open(path, "r", encoding="utf-8") as file:
        for line in file:
            u, v = line.strip().split()
            edges.append((int(u), int(v)))

    return edges


def read_feat(path: Path) -> dict[int, list[int]]:
    features = {}

    with open(path, "r", encoding="utf-8") as file:
        for line in file:
            values = line.strip().split()
            node_id = int(values[0])
            node_features = list(map(int, values[1:]))

            features[node_id] = node_features

    return features


def read_egofeat(path: Path) -> list[int]:
    with open(path, "r", encoding="utf-8") as file:
        values = file.readline().strip().split()

    return list(map(int, values))
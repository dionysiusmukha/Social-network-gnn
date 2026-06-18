from pathlib import Path

import networkx as nx

from app.recommender.load_snap import read_edges, read_feat, read_egofeat


def build_ego_graph(data_dir: str, ego_id: int) -> nx.Graph:
    data_path = Path(data_dir)

    edges_path = data_path / f"{ego_id}.edges"
    feat_path = data_path / f"{ego_id}.feat"
    egofeat_path = data_path / f"{ego_id}.egofeat"

    edges = read_edges(edges_path)
    features = read_feat(feat_path)
    ego_features = read_egofeat(egofeat_path)

    graph = nx.Graph()

    graph.add_edges_from(edges)

    graph.add_node(ego_id)

    for node_id in features.keys():
        graph.add_edge(ego_id, node_id)

    nx.set_node_attributes(
        graph,
        features,
        "features"
    )

    graph.nodes[ego_id]["features"] = ego_features

    return graph


def print_graph_info(graph: nx.Graph):
    print("Nodes:", graph.number_of_nodes())
    print("Edges:", graph.number_of_edges())
    print("Is connected:", nx.is_connected(graph))

def get_ego_ids(data_dir: str) -> list[int]:
    data_path = Path(data_dir)

    ego_ids = []

    for file_path in data_path.glob("*.edges"):
        ego_id = int(file_path.stem)
        ego_ids.append(ego_id)

    return sorted(ego_ids)


def build_full_graph(data_dir: str) -> nx.Graph:
    ego_ids = get_ego_ids(data_dir)

    full_graph = nx.Graph()

    for ego_id in ego_ids:
        ego_graph = build_ego_graph(
            data_dir=data_dir,
            ego_id=ego_id
        )

        full_graph = nx.compose(
            full_graph,
            ego_graph
        )

        print(
            f"Ego {ego_id}: "
            f"{ego_graph.number_of_nodes()} nodes, "
            f"{ego_graph.number_of_edges()} edges"
        )

    return full_graph
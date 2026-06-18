import networkx as nx
import numpy as np
import torch
from torch_geometric.data import Data


def build_node_mapping(graph: nx.Graph) -> dict[int, int]:
    return {
        node_id: index
        for index, node_id in enumerate(graph.nodes())
    }


def create_structural_features(graph: nx.Graph, node_mapping: dict[int, int]) -> torch.Tensor:
    degrees = dict(graph.degree())
    clustering = nx.clustering(graph)
    pagerank = nx.pagerank(graph)

    max_degree = max(degrees.values(), default=0)

    features = np.zeros(
        (graph.number_of_nodes(), 3),
        dtype=np.float32
    )

    for node_id, index in node_mapping.items():
        degree = degrees[node_id] / max_degree if max_degree > 0 else 0.0
        cluster = clustering[node_id]
        pr = pagerank[node_id]

        features[index] = [
            degree,
            cluster,
            pr
        ]

    return torch.tensor(features, dtype=torch.float)


def create_edge_index(graph: nx.Graph, node_mapping: dict[int, int]) -> torch.Tensor:
    edges = []

    for u, v in graph.edges():
        u_idx = node_mapping[u]
        v_idx = node_mapping[v]

        edges.append([u_idx, v_idx])
        edges.append([v_idx, u_idx])

    edge_index = torch.tensor(
        edges,
        dtype=torch.long
    )

    if edge_index.numel() == 0:
        return torch.empty((2, 0), dtype=torch.long)

    edge_index = edge_index.t().contiguous()

    return edge_index


def graph_to_pyg_data(graph: nx.Graph) -> tuple[Data, dict[int, int]]:
    node_mapping = build_node_mapping(graph)

    x = create_structural_features(
        graph,
        node_mapping
    )

    edge_index = create_edge_index(
        graph,
        node_mapping
    )

    data = Data(
        x=x,
        edge_index=edge_index
    )

    return data, node_mapping

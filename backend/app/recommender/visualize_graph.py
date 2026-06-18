from pathlib import Path

import matplotlib.pyplot as plt
import networkx as nx

from app.recommender.build_graph import build_ego_graph, build_full_graph


def save_ego_graph():
    graph = build_ego_graph("../data/facebook", ego_id=0)

    output_dir = Path("reports/figures")
    output_dir.mkdir(parents=True, exist_ok=True)

    plt.figure(figsize=(12, 10))

    pos = nx.spring_layout(
        graph,
        seed=42,
        k=0.15
    )

    degrees = dict(graph.degree())
    node_sizes = [
        80 + degrees[node] * 8
        for node in graph.nodes()
    ]

    nx.draw_networkx_nodes(
        graph,
        pos,
        node_size=node_sizes,
        alpha=0.75
    )

    nx.draw_networkx_edges(
        graph,
        pos,
        alpha=0.15,
        width=0.6
    )

    nx.draw_networkx_nodes(
        graph,
        pos,
        nodelist=[0],
        node_size=500
    )

    plt.title("Визуализация ego-сети пользователя 0")
    plt.axis("off")

    plt.savefig(
        output_dir / "ego_graph_0.png",
        dpi=300,
        bbox_inches="tight"
    )

    plt.close()


def save_sample_subgraph():
    graph = build_full_graph("../data/facebook")

    output_dir = Path("reports/figures")
    output_dir.mkdir(parents=True, exist_ok=True)

    degrees = dict(graph.degree())

    top_nodes = sorted(
        degrees,
        key=degrees.get,
        reverse=True
    )[:150]

    subgraph = graph.subgraph(top_nodes).copy()

    plt.figure(figsize=(12, 10))

    pos = nx.spring_layout(
        subgraph,
        seed=42,
        k=0.25
    )

    node_sizes = [
        40 + subgraph.degree(node) * 10
        for node in subgraph.nodes()
    ]

    nx.draw_networkx_nodes(
        subgraph,
        pos,
        node_size=node_sizes,
        alpha=0.8
    )

    nx.draw_networkx_edges(
        subgraph,
        pos,
        alpha=0.2,
        width=0.7
    )

    plt.title("Подграф наиболее связанных пользователей SNAP")
    plt.axis("off")

    plt.savefig(
        output_dir / "top_users_subgraph.png",
        dpi=300,
        bbox_inches="tight"
    )

    plt.close()


def save_degree_distribution():
    graph = build_full_graph("../data/facebook")

    output_dir = Path("reports/figures")
    output_dir.mkdir(parents=True, exist_ok=True)

    degrees = [
        degree
        for _, degree in graph.degree()
    ]

    plt.figure(figsize=(10, 6))

    plt.hist(
        degrees,
        bins=50,
        edgecolor="black"
    )

    plt.title("Распределение степеней вершин в графе SNAP")
    plt.xlabel("Степень вершины")
    plt.ylabel("Количество вершин")

    plt.savefig(
        output_dir / "degree_distribution.png",
        dpi=300,
        bbox_inches="tight"
    )

    plt.close()


def main():
    save_ego_graph()
    save_sample_subgraph()
    save_degree_distribution()

    print("Figures saved to reports/figures")


if __name__ == "__main__":
    main()
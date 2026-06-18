import torch

from app.recommender.build_graph import build_full_graph
from app.recommender.graph_data import graph_to_pyg_data
from app.recommender.model import GraphSAGEModel


def load_model(model_path: str, device):
    checkpoint = torch.load(
        model_path,
        map_location=device
    )

    model = GraphSAGEModel(
        in_channels=checkpoint["in_channels"],
        hidden_channels=checkpoint["hidden_channels"]
    )

    model.load_state_dict(checkpoint["model_state_dict"])
    model.to(device)
    model.eval()

    return model, checkpoint["node_mapping"]


@torch.no_grad()
def recommend_for_node(
        model,
        data,
        graph,
        node_mapping,
        original_node_id: int,
        top_k: int = 10,
        device="cpu"
):
    if original_node_id not in node_mapping:
        raise ValueError(f"Node {original_node_id} not found in graph")

    reverse_mapping = {
        index: node_id
        for node_id, index in node_mapping.items()
    }

    node_idx = node_mapping[original_node_id]

    existing_neighbors = set(graph.neighbors(original_node_id))
    existing_neighbors.add(original_node_id)

    candidate_original_ids = [
        node_id
        for node_id in graph.nodes()
        if node_id not in existing_neighbors
    ]

    candidate_indices = [
        node_mapping[node_id]
        for node_id in candidate_original_ids
    ]

    src = torch.full(
        (len(candidate_indices),),
        node_idx,
        dtype=torch.long
    )

    dst = torch.tensor(
        candidate_indices,
        dtype=torch.long
    )

    edge_label_index = torch.stack(
        [src, dst],
        dim=0
    ).to(device)

    data = data.to(device)

    logits = model(
        data.x,
        data.edge_index,
        edge_label_index
    )

    scores = torch.sigmoid(logits).cpu()

    top_scores, top_indices = torch.topk(
        scores,
        k=min(top_k, len(scores))
    )

    recommendations = []

    for score, candidate_pos in zip(top_scores, top_indices):
        candidate_original_id = candidate_original_ids[
            candidate_pos.item()
        ]

        recommendations.append({
            "user_id": original_node_id,
            "recommended_user_id": candidate_original_id,
            "score": float(score.item())
        })

    return recommendations


def main():
    device = torch.device(
        "cuda" if torch.cuda.is_available() else "cpu"
    )

    graph = build_full_graph("../data/facebook")
    data, node_mapping = graph_to_pyg_data(graph)

    model, saved_node_mapping = load_model(
        "app/recommender/model.pt",
        device
    )

    # Проверим рекомендации для SNAP-узла 0
    recommendations = recommend_for_node(
        model=model,
        data=data,
        graph=graph,
        node_mapping=saved_node_mapping,
        original_node_id=0,
        top_k=10,
        device=device
    )

    print("\nRecommendations for node 0:")

    for rec in recommendations:
        print(rec)


if __name__ == "__main__":
    main()
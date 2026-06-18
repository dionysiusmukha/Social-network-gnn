from app.recommender.build_graph import build_full_graph, print_graph_info
from app.recommender.graph_data import graph_to_pyg_data
from app.recommender.split_edges import (
    split_for_link_prediction,
    print_split_info
)

graph = build_full_graph("../data/facebook")

print("\nFull graph:")
print_graph_info(graph)

data, node_mapping = graph_to_pyg_data(graph)

print("\nPyG Data:")
print(data)

print("\nNode features shape:")
print(data.x.shape)

print("\nEdge index shape:")
print(data.edge_index.shape)

train_data, val_data, test_data = split_for_link_prediction(data)

print_split_info(
    train_data,
    val_data,
    test_data
)
import torch
from torch_geometric.transforms import RandomLinkSplit


def split_for_link_prediction(data):
    transform = RandomLinkSplit(
        num_val=0.1,
        num_test=0.1,
        is_undirected=True,
        add_negative_train_samples=True,
        neg_sampling_ratio=1.0,
    )

    train_data, val_data, test_data = transform(data)

    return train_data, val_data, test_data


def print_split_info(train_data, val_data, test_data):
    print("\nTrain data:")
    print(train_data)
    print("edge_label_index:", train_data.edge_label_index.shape)
    print("edge_label:", train_data.edge_label.shape)

    print("\nValidation data:")
    print(val_data)
    print("edge_label_index:", val_data.edge_label_index.shape)
    print("edge_label:", val_data.edge_label.shape)

    print("\nTest data:")
    print(test_data)
    print("edge_label_index:", test_data.edge_label_index.shape)
    print("edge_label:", test_data.edge_label.shape)
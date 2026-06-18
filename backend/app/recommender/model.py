import torch
from torch import nn
from torch_geometric.nn import SAGEConv


class GraphSAGEEncoder(nn.Module):
    def __init__(self, in_channels: int, hidden_channels: int):
        super().__init__()

        self.conv1 = SAGEConv(in_channels, hidden_channels)
        self.conv2 = SAGEConv(hidden_channels, hidden_channels)

        self.relu = nn.ReLU()
        self.dropout = nn.Dropout(p=0.3)

    def forward(self, x, edge_index):
        x = self.conv1(x, edge_index)
        x = self.relu(x)
        x = self.dropout(x)

        x = self.conv2(x, edge_index)

        return x


class LinkPredictor(nn.Module):
    def __init__(self, hidden_channels: int):
        super().__init__()

        self.layers = nn.Sequential(
            nn.Linear(hidden_channels * 2, hidden_channels),
            nn.ReLU(),
            nn.Dropout(p=0.3),
            nn.Linear(hidden_channels, 1)
        )

    def forward(self, node_embeddings, edge_label_index):
        src = edge_label_index[0]
        dst = edge_label_index[1]

        src_emb = node_embeddings[src]
        dst_emb = node_embeddings[dst]

        edge_emb = torch.cat(
            [src_emb, dst_emb],
            dim=1
        )

        return self.layers(edge_emb).view(-1)


class GraphSAGEModel(nn.Module):
    def __init__(self, in_channels: int, hidden_channels: int):
        super().__init__()

        self.encoder = GraphSAGEEncoder(
            in_channels=in_channels,
            hidden_channels=hidden_channels
        )

        self.predictor = LinkPredictor(
            hidden_channels=hidden_channels
        )

    def forward(self, x, edge_index, edge_label_index):
        node_embeddings = self.encoder(
            x,
            edge_index
        )

        logits = self.predictor(
            node_embeddings,
            edge_label_index
        )

        return logits
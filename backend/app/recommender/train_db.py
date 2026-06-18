import argparse
import csv
from pathlib import Path

import torch
from sklearn.metrics import average_precision_score, roc_auc_score
from torch import nn
from torch.optim import Adam

from app.database import SessionLocal
from app.recommender.db_graph import DB_FEATURE_NAMES, build_user_graph, graph_to_db_pyg_data
from app.recommender.model import GraphSAGEModel
from app.recommender.split_edges import split_for_link_prediction


def train_one_epoch(model, data, optimizer, criterion, device):
    model.train()
    optimizer.zero_grad()

    data = data.to(device)

    logits = model(
        data.x,
        data.edge_index,
        data.edge_label_index
    )

    loss = criterion(
        logits,
        data.edge_label.float()
    )

    loss.backward()
    optimizer.step()

    return loss.item()


@torch.no_grad()
def evaluate(model, data, criterion, device):
    model.eval()

    data = data.to(device)

    logits = model(
        data.x,
        data.edge_index,
        data.edge_label_index
    )

    loss = criterion(
        logits,
        data.edge_label.float()
    )

    probs = torch.sigmoid(logits).cpu().numpy()
    labels = data.edge_label.cpu().numpy()

    return (
        loss.item(),
        roc_auc_score(labels, probs),
        average_precision_score(labels, probs)
    )


def save_checkpoint(
        model,
        node_mapping,
        data,
        hidden_channels,
        epoch,
        val_auc,
        val_ap,
        path
):
    torch.save(
        {
            "model_state_dict": model.state_dict(),
            "node_mapping": node_mapping,
            "in_channels": data.x.shape[1],
            "hidden_channels": hidden_channels,
            "feature_names": DB_FEATURE_NAMES,
            "best_epoch": epoch,
            "best_val_auc": val_auc,
            "best_val_ap": val_ap,
            "source": "database",
        },
        path
    )


def parse_args():
    parser = argparse.ArgumentParser(
        description="Train GraphSAGE recommendations model on application database."
    )

    parser.add_argument(
        "--epochs",
        type=int,
        default=500
    )
    parser.add_argument(
        "--patience",
        type=int,
        default=40
    )
    parser.add_argument(
        "--hidden-channels",
        type=int,
        default=64
    )
    parser.add_argument(
        "--lr",
        type=float,
        default=0.001
    )
    parser.add_argument(
        "--weight-decay",
        type=float,
        default=1e-5
    )
    parser.add_argument(
        "--model-path",
        default="app/recommender/model_db.pt"
    )

    return parser.parse_args()


def main():
    args = parse_args()

    device = torch.device(
        "cuda" if torch.cuda.is_available() else "cpu"
    )

    db = SessionLocal()

    try:
        graph = build_user_graph(db)
        data, node_mapping = graph_to_db_pyg_data(
            db=db,
            graph=graph
        )
    finally:
        db.close()

    if graph.number_of_edges() < 10:
        raise RuntimeError(
            "Not enough follow edges to train DB GraphSAGE model."
        )

    print("Device:", device)
    print("Nodes:", graph.number_of_nodes())
    print("Edges:", graph.number_of_edges())
    print("Features:", ", ".join(DB_FEATURE_NAMES))

    train_data, val_data, test_data = split_for_link_prediction(data)

    model = GraphSAGEModel(
        in_channels=data.x.shape[1],
        hidden_channels=args.hidden_channels
    ).to(device)

    optimizer = Adam(
        model.parameters(),
        lr=args.lr,
        weight_decay=args.weight_decay
    )
    criterion = nn.BCEWithLogitsLoss()

    metrics_dir = Path("reports/metrics")
    metrics_dir.mkdir(parents=True, exist_ok=True)

    metrics_path = metrics_dir / "graphsage_db_training_metrics.csv"
    test_metrics_path = metrics_dir / "graphsage_db_test_metrics.csv"
    model_path = Path(args.model_path)

    best_val_auc = 0.0
    best_epoch = 0
    patience_counter = 0
    min_delta = 0.0001

    with open(metrics_path, "w", newline="", encoding="utf-8") as metrics_file:
        writer = csv.writer(metrics_file)
        writer.writerow([
            "epoch",
            "train_loss",
            "val_loss",
            "val_auc",
            "val_ap",
            "is_best"
        ])

        for epoch in range(1, args.epochs + 1):
            train_loss = train_one_epoch(
                model=model,
                data=train_data,
                optimizer=optimizer,
                criterion=criterion,
                device=device
            )
            val_loss, val_auc, val_ap = evaluate(
                model=model,
                data=val_data,
                criterion=criterion,
                device=device
            )

            is_best = val_auc > best_val_auc + min_delta

            if is_best:
                best_val_auc = val_auc
                best_epoch = epoch
                patience_counter = 0

                save_checkpoint(
                    model=model,
                    node_mapping=node_mapping,
                    data=data,
                    hidden_channels=args.hidden_channels,
                    epoch=epoch,
                    val_auc=val_auc,
                    val_ap=val_ap,
                    path=model_path
                )
            else:
                patience_counter += 1

            print(
                f"Epoch {epoch:03d} | "
                f"Train Loss: {train_loss:.4f} | "
                f"Val Loss: {val_loss:.4f} | "
                f"Val AUC: {val_auc:.4f} | "
                f"Val AP: {val_ap:.4f} | "
                f"Best: {best_val_auc:.4f} "
                f"(epoch {best_epoch})"
            )

            writer.writerow([
                epoch,
                train_loss,
                val_loss,
                val_auc,
                val_ap,
                int(is_best)
            ])
            metrics_file.flush()

            if patience_counter >= args.patience:
                print(
                    f"\nEarly stopping at epoch {epoch}. "
                    f"Best epoch: {best_epoch}, "
                    f"Best Val AUC: {best_val_auc:.4f}"
                )
                break

    checkpoint = torch.load(
        model_path,
        map_location=device
    )
    model.load_state_dict(
        checkpoint["model_state_dict"]
    )

    test_loss, test_auc, test_ap = evaluate(
        model=model,
        data=test_data,
        criterion=criterion,
        device=device
    )

    with open(test_metrics_path, "w", newline="", encoding="utf-8") as test_file:
        writer = csv.writer(test_file)
        writer.writerow([
            "best_epoch",
            "test_loss",
            "test_auc",
            "test_ap"
        ])
        writer.writerow([
            checkpoint["best_epoch"],
            test_loss,
            test_auc,
            test_ap
        ])

    print("\nTest:")
    print(f"Best epoch: {checkpoint['best_epoch']}")
    print(f"Loss: {test_loss:.4f}")
    print(f"AUC:  {test_auc:.4f}")
    print(f"AP:   {test_ap:.4f}")
    print(f"\nTraining metrics saved to {metrics_path}")
    print(f"Test metrics saved to {test_metrics_path}")
    print(f"DB model saved to {model_path}")


if __name__ == "__main__":
    main()

import os
import sys
import argparse
import logging
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.models.detector import WeaponDetector
from backend.database import log_training_run, update_training_run
from ml_pipeline.dataset_loader import DatasetLoader

logger = logging.getLogger(__name__)


def train_weapon_detector(
    data_yaml: str,
    model_name: str = "yolov8n.pt",
    epochs: int = 100,
    imgsz: int = 640,
    batch: int = 16,
    device: str = "cpu",
    patience: int = 20,
    save_period: int = 10,
    project: str = "runs/train",
    name: str = None,
    pretrained: bool = True,
    optimizer: str = "Adam",
    lr0: float = 0.001,
    lrf: float = 0.01,
    augment: bool = True,
    mosaic: float = 1.0,
    mixup: float = 0.1,
    degrees: float = 10.0,
    translate: float = 0.1,
    scale: float = 0.5,
    shear: float = 2.0,
    **kwargs
):
    if name is None:
        name = f"weapon_detector_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    run_id = None
    try:
        import asyncio
        loop = asyncio.new_event_loop()
        run_id = loop.run_until_complete(log_training_run(
            model_name=model_name,
            epochs=epochs,
            batch_size=batch,
            img_size=imgsz,
            dataset_path=data_yaml,
            status="running"
        ))
        loop.close()
    except Exception as e:
        logger.warning(f"Could not log training start to DB: {e}")

    logger.info(f"Starting training: model={model_name}, epochs={epochs}, imgsz={imgsz}, batch={batch}")
    logger.info(f"Dataset: {data_yaml}")

    detector = WeaponDetector(model_path=model_name if pretrained else None)
    detector.initialize()

    if not os.path.exists(data_yaml):
        logger.error(f"Dataset YAML not found: {data_yaml}")
        return None

    train_args = {
        "data": data_yaml,
        "epochs": epochs,
        "imgsz": imgsz,
        "batch": batch,
        "device": device,
        "patience": patience,
        "save_period": save_period,
        "project": project,
        "name": name,
        "optimizer": optimizer,
        "lr0": lr0,
        "lrf": lrf,
        "augment": augment,
        "mosaic": mosaic,
        "mixup": mixup,
        "degrees": degrees,
        "translate": translate,
        "scale": scale,
        "shear": shear,
    }
    train_args.update(kwargs)

    try:
        results = detector.model.train(**train_args)
        best_map = results.results_dict.get('metrics/mAP50-95(B)', 0) if hasattr(results, 'results_dict') else 0
        final_map = results.results_dict.get('metrics/mAP50(B)', 0) if hasattr(results, 'results_dict') else 0

        weights_path = os.path.join(project, name, "weights", "best.pt")

        if run_id:
            try:
                loop = asyncio.new_event_loop()
                loop.run_until_complete(update_training_run(
                    run_id, status="completed", best_map=best_map, final_map=final_map,
                    weights_path=weights_path if os.path.exists(weights_path) else None
                ))
                loop.close()
            except Exception as e:
                logger.warning(f"Could not update training run in DB: {e}")

        logger.info(f"Training completed. Best mAP: {best_map:.4f}")
        logger.info(f"Model weights saved to: {weights_path}")

        return {
            "run_id": run_id,
            "results": results,
            "best_map": best_map,
            "final_map": final_map,
            "weights_path": weights_path if os.path.exists(weights_path) else None,
        }
    except Exception as e:
        logger.error(f"Training failed: {e}")
        if run_id:
            try:
                loop = asyncio.new_event_loop()
                loop.run_until_complete(update_training_run(run_id, status="failed"))
                loop.close()
            except Exception:
                pass
        raise


def main():
    parser = argparse.ArgumentParser(description="Train weapon detection model")
    parser.add_argument("--data", required=True, help="Path to data.yaml")
    parser.add_argument("--model", default="yolov8n.pt", help="Base model")
    parser.add_argument("--epochs", type=int, default=100)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--project", default="runs/train")
    parser.add_argument("--name", default=None)
    parser.add_argument("--patience", type=int, default=20)
    parser.add_argument("--optimizer", default="Adam")
    parser.add_argument("--lr0", type=float, default=0.001)
    parser.add_argument("--augment", action="store_true", default=True)
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')

    result = train_weapon_detector(
        data_yaml=args.data,
        model_name=args.model,
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        device=args.device,
        project=args.project,
        name=args.name,
        patience=args.patience,
        optimizer=args.optimizer,
        lr0=args.lr0,
        augment=args.augment,
    )
    if result:
        print(f"Training complete! Best mAP: {result['best_map']:.4f}")
        print(f"Weights: {result['weights_path']}")


if __name__ == "__main__":
    main()

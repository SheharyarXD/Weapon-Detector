import os
import sys
import argparse
import logging
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List

sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np
from backend.models.detector import WeaponDetector

logger = logging.getLogger(__name__)


def evaluate_model(
    model_path: str,
    data_yaml: str,
    imgsz: int = 640,
    batch: int = 16,
    device: str = "cpu",
    split: str = "val",
    conf: float = 0.25,
    iou: float = 0.45,
    save_json: bool = True,
    project: str = "runs/val",
    name: str = None,
) -> Dict[str, Any]:
    if name is None:
        name = f"eval_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    logger.info(f"Evaluating model: {model_path}")
    logger.info(f"Dataset: {data_yaml}, split: {split}")

    if not os.path.exists(model_path):
        logger.error(f"Model not found: {model_path}")
        return None
    if not os.path.exists(data_yaml):
        logger.error(f"Dataset YAML not found: {data_yaml}")
        return None

    detector = WeaponDetector(model_path=model_path, conf_threshold=conf, iou_threshold=iou)
    detector.initialize()

    try:
        results = detector.model.val(
            data=data_yaml,
            imgsz=imgsz,
            batch=batch,
            device=device,
            split=split,
            save_json=save_json,
            project=project,
            name=name,
        )

        metrics = {}
        if hasattr(results, 'results_dict'):
            metrics = results.results_dict
        elif hasattr(results, 'box'):
            box = results.box
            metrics = {
                "mAP50": float(box.map50) if hasattr(box, 'map50') else 0,
                "mAP50-95": float(box.map) if hasattr(box, 'map') else 0,
                "mAP75": float(box.map75) if hasattr(box, 'map75') else 0,
            }

        per_class = {}
        if hasattr(results, 'boxes') and hasattr(results.boxes, 'ap_class_index'):
            for i, cls_id in enumerate(results.boxes.ap_class_index):
                cls_name = results.names.get(int(cls_id), f"class_{cls_id}")
                ap = results.boxes.ap[i] if hasattr(results.boxes, 'ap') else 0
                per_class[cls_name] = float(ap)

        summary = {
            "model": model_path,
            "dataset": data_yaml,
            "split": split,
            "timestamp": datetime.now().isoformat(),
            "metrics": metrics,
            "per_class_ap": per_class,
            "num_images": len(results.images) if hasattr(results, 'images') else 0,
            "num_classes": len(results.names) if hasattr(results, 'names') else 0,
            "class_names": list(results.names.values()) if hasattr(results, 'names') else [],
        }

        output_dir = Path(project) / name
        output_dir.mkdir(parents=True, exist_ok=True)
        summary_path = output_dir / "evaluation_summary.json"
        with open(summary_path, 'w') as f:
            json.dump(summary, f, indent=2)

        logger.info(f"Evaluation complete. mAP50: {metrics.get('metrics/mAP50(B)', metrics.get('mAP50', 0)):.4f}")
        logger.info(f"Summary saved to: {summary_path}")

        return summary

    except Exception as e:
        logger.error(f"Evaluation failed: {e}")
        raise


def compare_models(model_paths: List[str], data_yaml: str, **kwargs) -> Dict[str, Any]:
    results = []
    for model_path in model_paths:
        logger.info(f"Evaluating: {model_path}")
        result = evaluate_model(model_path, data_yaml, **kwargs)
        if result:
            results.append(result)

    comparison = {
        "timestamp": datetime.now().isoformat(),
        "dataset": data_yaml,
        "models": []
    }

    for r in results:
        model_name = Path(r["model"]).stem
        metrics = r.get("metrics", {})
        comparison["models"].append({
            "name": model_name,
            "path": r["model"],
            "mAP50": metrics.get("metrics/mAP50(B)", metrics.get("mAP50", 0)),
            "mAP50-95": metrics.get("metrics/mAP50-95(B)", metrics.get("mAP50-95", 0)),
            "per_class_ap": r.get("per_class_ap", {}),
        })

    comparison["models"].sort(key=lambda x: x["mAP50-95"], reverse=True)
    logger.info("Model comparison complete")
    for m in comparison["models"]:
        logger.info(f"  {m['name']}: mAP50={m['mAP50']:.4f}, mAP50-95={m['mAP50-95']:.4f}")

    return comparison


def export_model(model_path: str, format: str = "onnx", **kwargs):
    logger.info(f"Exporting model {model_path} to {format}")
    detector = WeaponDetector(model_path=model_path)
    detector.initialize()
    export_path = detector.export(format=format, **kwargs)
    logger.info(f"Model exported to: {export_path}")
    return export_path


def main():
    parser = argparse.ArgumentParser(description="Evaluate weapon detection model")
    parser.add_argument("--model", required=True, help="Path to model weights")
    parser.add_argument("--data", required=True, help="Path to data.yaml")
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--split", default="val")
    parser.add_argument("--conf", type=float, default=0.25)
    parser.add_argument("--iou", type=float, default=0.45)
    parser.add_argument("--project", default="runs/val")
    parser.add_argument("--name", default=None)
    parser.add_argument("--export", help="Export format (onnx, torchscript, etc.)")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')

    result = evaluate_model(
        model_path=args.model,
        data_yaml=args.data,
        imgsz=args.imgsz,
        batch=args.batch,
        device=args.device,
        split=args.split,
        conf=args.conf,
        iou=args.iou,
        project=args.project,
        name=args.name,
    )

    if result:
        print(json.dumps(result, indent=2))

        if args.export:
            export_model(args.model, format=args.export)


if __name__ == "__main__":
    main()

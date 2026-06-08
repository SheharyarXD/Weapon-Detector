#!/usr/bin/env python3
"""Download and prepare the Kaggle weapon dataset for YOLO training."""
import os
import sys
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')
logger = logging.getLogger(__name__)


def download_and_prepare():
    dataset_name = "raghavnanjappan/weapon-dataset-for-yolov5"
    output_dir = Path("datasets")
    output_dir.mkdir(parents=True, exist_ok=True)

    logger.info(f"Downloading dataset: {dataset_name}")
    logger.info("This requires Kaggle API credentials (kaggle.json)")

    try:
        import subprocess
        result = subprocess.run(
            [sys.executable, "-m", "pip", "install", "-q", "kaggle"],
            capture_output=True, text=True
        )

        result = subprocess.run(
            ["kaggle", "datasets", "download", "-d", dataset_name, "-p", str(output_dir), "--unzip"],
            capture_output=True, text=True, timeout=600
        )

        if result.returncode == 0:
            logger.info("Dataset downloaded successfully")
        else:
            logger.warning(f"Kaggle CLI download issue: {result.stderr}")
            logger.info("Attempting manual download...")

    except FileNotFoundError:
        logger.warning("Kaggle CLI not found. Installing...")
        try:
            import subprocess
            subprocess.run([sys.executable, "-m", "pip", "install", "kaggle"], check=True)
            logger.info("Kaggle installed. Please run again after setting up kaggle.json credentials.")
        except Exception as e:
            logger.error(f"Could not install kaggle: {e}")
    except Exception as e:
        logger.error(f"Download error: {e}")

    expected_path = output_dir / "weapon-dataset-for-yolov5"
    if expected_path.exists():
        logger.info(f"Dataset found at: {expected_path}")
    else:
        subdirs = [d for d in output_dir.iterdir() if d.is_dir()]
        if subdirs:
            expected_path = subdirs[0]
            logger.info(f"Dataset found at: {expected_path}")

    from ml_pipeline.dataset_loader import prepare_weapon_dataset
    yaml_path = prepare_weapon_dataset(str(expected_path) if expected_path.exists() else str(output_dir))

    if yaml_path:
        logger.info(f"Dataset ready for training: {yaml_path}")
    else:
        logger.warning("Could not fully prepare dataset. Please check the downloaded files.")

    return str(expected_path) if expected_path.exists() else str(output_dir)


if __name__ == "__main__":
    download_and_prepare()

import os
import shutil
import random
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import xml.etree.ElementTree as ET
import logging
import yaml
import cv2
import numpy as np

logger = logging.getLogger(__name__)


class DatasetLoader:
    def __init__(self, dataset_path: str, output_dir: str = "datasets/yolo_formatted"):
        self.dataset_path = Path(dataset_path)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.class_names = []
        self.class_map = {}
        self.images = []
        self.labels = []

    def discover_format(self) -> str:
        if list(self.dataset_path.glob("**/*.yaml")) or list(self.dataset_path.glob("**/*.yml")):
            return "yolo"
        elif list(self.dataset_path.glob("**/Annotations/**/*.xml")) or list(self.dataset_path.glob("**/*.xml")):
            return "pascal_voc"
        elif list(self.dataset_path.glob("**/*.csv")):
            return "csv"
        elif list(self.dataset_path.glob("**/images/**")) and list(self.dataset_path.glob("**/labels/**")):
            return "yolo_raw"
        elif list(self.dataset_path.glob("**/*.txt")) and list(self.dataset_path.glob("**/*.jpg")):
            return "yolo_flat"
        return "unknown"

    def load(self) -> Dict:
        fmt = self.discover_format()
        logger.info(f"Detected dataset format: {fmt}")
        if fmt == "yolo":
            return self._load_yolo()
        elif fmt == "pascal_voc":
            return self._load_pascal_voc()
        elif fmt == "yolo_raw" or fmt == "yolo_flat":
            return self._load_yolo_raw()
        else:
            return self._load_generic()

    def _load_yolo(self) -> Dict:
        yaml_files = list(self.dataset_path.glob("**/*.yaml")) + list(self.dataset_path.glob("**/*.yml"))
        if yaml_files:
            with open(yaml_files[0], 'r') as f:
                data = yaml.safe_load(f)
            self.class_names = data.get('names', [])
            self.class_map = {i: name for i, name in enumerate(self.class_names)}
            logger.info(f"YOLO dataset loaded: {len(self.class_names)} classes")
            logger.info(f"Classes: {self.class_names}")
            return {
                "format": "yolo",
                "yaml_path": str(yaml_files[0]),
                "class_names": self.class_names,
                "class_map": self.class_map,
                "train_path": data.get('train', ''),
                "val_path": data.get('val', ''),
                "test_path": data.get('test', ''),
                "nc": data.get('nc', len(self.class_names)),
            }
        return self._load_yolo_raw()

    def _load_yolo_raw(self) -> Dict:
        images_dir = self.dataset_path / "images"
        labels_dir = self.dataset_path / "labels"
        if not images_dir.exists():
            images_dir = self.dataset_path
        if not labels_dir.exists():
            labels_dir = self.dataset_path
        self.images = sorted(list(images_dir.glob("**/*.jpg")) + list(images_dir.glob("**/*.png")) + list(images_dir.glob("**/*.jpeg")))
        self.labels = sorted(list(labels_dir.glob("**/*.txt")))
        self._infer_classes_from_labels()
        logger.info(f"YOLO raw dataset: {len(self.images)} images, {len(self.labels)} labels")
        return {
            "format": "yolo_raw",
            "images": [str(p) for p in self.images],
            "labels": [str(p) for p in self.labels],
            "class_names": self.class_names,
            "class_map": self.class_map,
            "dataset_path": str(self.dataset_path),
        }

    def _load_pascal_voc(self) -> Dict:
        xml_files = list(self.dataset_path.glob("**/*.xml"))
        images = list(self.dataset_path.glob("**/*.jpg")) + list(self.dataset_path.glob("**/*.png"))
        logger.info(f"Pascal VOC dataset: {len(xml_files)} annotations, {len(images)} images")
        classes = set()
        for xml_file in xml_files[:100]:
            try:
                tree = ET.parse(xml_file)
                root = tree.getroot()
                for obj in root.findall('object'):
                    cls = obj.find('name')
                    if cls is not None:
                        classes.add(cls.text)
            except Exception:
                pass
        self.class_names = sorted(list(classes))
        self.class_map = {name: i for i, name in enumerate(self.class_names)}
        return {
            "format": "pascal_voc",
            "xml_files": [str(p) for p in xml_files],
            "images": [str(p) for p in images],
            "class_names": self.class_names,
            "class_map": self.class_map,
        }

    def _load_generic(self) -> Dict:
        images = list(self.dataset_path.glob("**/*.jpg")) + list(self.dataset_path.glob("**/*.png")) + list(self.dataset_path.glob("**/*.jpeg"))
        labels = list(self.dataset_path.glob("**/*.txt"))
        logger.info(f"Generic dataset: {len(images)} images, {len(labels)} labels")
        self.images = images
        self.labels = labels
        self._infer_classes_from_labels()
        return {
            "format": "generic",
            "images": [str(p) for p in images],
            "labels": [str(p) for p in labels],
            "class_names": self.class_names,
            "class_map": self.class_map,
        }

    def _infer_classes_from_labels(self):
        classes = set()
        for label_file in self.labels[:500]:
            try:
                with open(label_file, 'r') as f:
                    for line in f:
                        parts = line.strip().split()
                        if parts:
                            classes.add(int(parts[0]))
            except Exception:
                pass
        if classes:
            max_cls = max(classes)
            default_names = ["handgun", "rifle", "knife", "person", "no_weapon"]
            self.class_names = [default_names[i] if i < len(default_names) else f"class_{i}" for i in range(max_cls + 1)]
            self.class_map = {i: name for i, name in enumerate(self.class_names)}
        else:
            self.class_names = ["object"]
            self.class_map = {0: "object"}

    def to_yolo_format(self, train_split=0.7, val_split=0.2, test_split=0.1) -> str:
        random.seed(42)
        all_images = [str(p) for p in self.images] if self.images else []
        if not all_images:
            all_images = sorted([str(p) for p in (self.dataset_path / "images").glob("**/*") if p.suffix.lower() in ['.jpg', '.jpeg', '.png']])
        if not all_images:
            all_images = sorted([str(p) for p in self.dataset_path.glob("**/*.jpg")])
        random.shuffle(all_images)
        n = len(all_images)
        if n == 0:
            logger.error("No images found for YOLO conversion")
            return None
        n_train = int(n * train_split)
        n_val = int(n * val_split)
        train_imgs = all_images[:n_train]
        val_imgs = all_images[n_train:n_train + n_val]
        test_imgs = all_images[n_train + n_val:]
        splits = {"train": train_imgs, "val": val_imgs, "test": test_imgs}
        for split_name, img_list in splits.items():
            split_dir = self.output_dir / split_name
            split_dir.mkdir(parents=True, exist_ok=True)
            (split_dir / "images").mkdir(exist_ok=True)
            (split_dir / "labels").mkdir(exist_ok=True)
            for img_path in img_list:
                src = Path(img_path)
                if not src.exists():
                    continue
                dst_img = split_dir / "images" / src.name
                shutil.copy2(src, dst_img)
                label_src = self._find_label(src)
                if label_src:
                    dst_label = split_dir / "labels" / (src.stem + ".txt")
                    if label_src.suffix.lower() == '.xml':
                        self._convert_pascal_to_yolo(label_src, dst_label, src)
                    else:
                        shutil.copy2(label_src, dst_label)
        data_yaml = {
            "path": str(self.output_dir.absolute()),
            "train": "train/images",
            "val": "val/images",
            "test": "test/images" if test_imgs else None,
            "nc": len(self.class_names),
            "names": self.class_names,
        }
        yaml_path = self.output_dir / "data.yaml"
        with open(yaml_path, 'w') as f:
            yaml.dump(data_yaml, f, default_flow_style=False)
        logger.info(f"YOLO format dataset saved to {self.output_dir}")
        logger.info(f"Train: {len(train_imgs)}, Val: {len(val_imgs)}, Test: {len(test_imgs)}")
        return str(yaml_path)

    def _find_label(self, img_path: Path) -> Optional[Path]:
        possible = [
            img_path.parent.parent / "labels" / (img_path.stem + ".txt"),
            img_path.parent.parent / "annotations" / (img_path.stem + ".txt"),
            img_path.parent.parent / "annotations" / (img_path.stem + ".xml"),
            img_path.parent / (img_path.stem + ".txt"),
            self.dataset_path / "labels" / (img_path.stem + ".txt"),
            self.dataset_path / "annotations" / (img_path.stem + ".xml"),
        ]
        for p in possible:
            if p.exists():
                return p
        return None

    def _convert_pascal_to_yolo(self, xml_path: Path, out_path: Path, img_path: Path):
        try:
            tree = ET.parse(xml_path)
            root = tree.getroot()
            size = root.find('size')
            img_w = int(size.find('width').text)
            img_h = int(size.find('height').text)
            lines = []
            for obj in root.findall('object'):
                cls = obj.find('name').text
                cls_id = self.class_map.get(cls, 0)
                bbox = obj.find('bndbox')
                xmin = float(bbox.find('xmin').text)
                ymin = float(bbox.find('ymin').text)
                xmax = float(bbox.find('xmax').text)
                ymax = float(bbox.find('ymax').text)
                x_center = ((xmin + xmax) / 2) / img_w
                y_center = ((ymin + ymax) / 2) / img_h
                w = (xmax - xmin) / img_w
                h = (ymax - ymin) / img_h
                lines.append(f"{cls_id} {x_center:.6f} {y_center:.6f} {w:.6f} {h:.6f}")
            with open(out_path, 'w') as f:
                f.write("\n".join(lines))
        except Exception as e:
            logger.warning(f"Failed to convert {xml_path}: {e}")


def download_kaggle_dataset(dataset_name: str, output_dir: str = "datasets") -> str:
    from pathlib import Path
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    try:
        import subprocess
        result = subprocess.run(
            ["kaggle", "datasets", "download", "-d", dataset_name, "-p", str(out), "--unzip"],
            capture_output=True, text=True, timeout=300
        )
        if result.returncode == 0:
            logger.info(f"Kaggle dataset downloaded: {dataset_name}")
            dataset_name_short = dataset_name.split("/")[-1]
            extracted = out / dataset_name_short
            if extracted.exists():
                return str(extracted)
            subdirs = [d for d in out.iterdir() if d.is_dir()]
            if subdirs:
                return str(subdirs[-1])
        else:
            logger.error(f"Kaggle download failed: {result.stderr}")
    except FileNotFoundError:
        logger.error("Kaggle CLI not found. Install with: pip install kaggle")
    except Exception as e:
        logger.error(f"Download error: {e}")
    return str(out)


def prepare_weapon_dataset(dataset_path: str, output_dir: str = "datasets/weapon_yolo") -> str:
    loader = DatasetLoader(dataset_path, output_dir)
    info = loader.load()
    yaml_path = loader.to_yolo_format()
    return yaml_path


if __name__ == "__main__":
    import sys
    logging.basicConfig(level=logging.INFO)
    if len(sys.argv) > 1:
        path = sys.argv[1]
        loader = DatasetLoader(path)
        info = loader.load()
        print(f"Format: {info['format']}")
        print(f"Classes: {info.get('class_names', [])}")
        yaml_path = loader.to_yolo_format()
        print(f"YOLO dataset saved to: {yaml_path}")
    else:
        print("Usage: python dataset_loader.py <dataset_path>")

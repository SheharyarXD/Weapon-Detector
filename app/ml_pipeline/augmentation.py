import cv2
import numpy as np
import random
import logging
from pathlib import Path
from typing import List, Tuple, Dict, Any, Callable, Optional
from albumentations import (
    Compose, BboxParams, HorizontalFlip, VerticalFlip, RandomRotate90,
    ShiftScaleRotate, RandomBrightnessContrast, HueSaturationValue,
    RGBShift, RandomGamma, GaussNoise, ISONoise, MultiplicativeNoise,
    Blur, MedianBlur, MotionBlur, GaussianBlur,
    RandomResizedCrop, RandomCrop, CenterCrop,
    CoarseDropout, Cutout,
    Normalize, ToFloat,
    CLAHE, Sharpen, Emboss, RandomShadow, RandomSunFlare,
)
import albumentations as A

logger = logging.getLogger(__name__)


class WeaponAugmentation:
    def __init__(
        self,
        img_size: int = 640,
        enable_geometric: bool = True,
        enable_color: bool = True,
        enable_noise: bool = True,
        enable_weather: bool = False,
        bbox_format: str = "yolo",
    ):
        self.img_size = img_size
        self.enable_geometric = enable_geometric
        self.enable_color = enable_color
        self.enable_noise = enable_noise
        self.enable_weather = enable_weather
        self.bbox_format = bbox_format

        self.geometric_transforms = self._build_geometric()
        self.color_transforms = self._build_color()
        self.noise_transforms = self._build_noise()
        self.weather_transforms = self._build_weather()

    def _build_geometric(self):
        return A.Compose([
            A.OneOf([
                A.HorizontalFlip(p=0.5),
                A.VerticalFlip(p=0.2),
                A.RandomRotate90(p=0.3),
            ], p=0.8),
            A.ShiftScaleRotate(
                shift_limit=0.1,
                scale_limit=0.2,
                rotate_limit=15,
                border_mode=cv2.BORDER_CONSTANT,
                value=0,
                p=0.6
            ),
            A.OneOf([
                A.RandomResizedCrop(self.img_size, self.img_size, scale=(0.8, 1.0), p=0.5),
                A.RandomCrop(self.img_size, self.img_size, p=0.3),
            ], p=0.4),
        ], bbox_params=A.BboxParams(format=self.bbox_format, label_fields=['class_labels']))

    def _build_color(self):
        return A.Compose([
            A.OneOf([
                A.RandomBrightnessContrast(brightness_limit=0.2, contrast_limit=0.2, p=0.8),
                A.RandomGamma(gamma_limit=(80, 120), p=0.5),
                A.CLAHE(clip_limit=2.0, p=0.3),
            ], p=0.7),
            A.OneOf([
                A.HueSaturationValue(hue_shift_limit=10, sat_shift_limit=30, val_shift_limit=20, p=0.6),
                A.RGBShift(r_shift_limit=10, g_shift_limit=10, b_shift_limit=10, p=0.3),
            ], p=0.5),
            A.Sharpen(alpha=(0.2, 0.5), lightness=(0.5, 1.0), p=0.3),
        ])

    def _build_noise(self):
        return A.Compose([
            A.OneOf([
                A.GaussNoise(var_limit=(10.0, 50.0), p=0.5),
                A.ISONoise(intensity=(0.1, 0.5), p=0.3),
                A.MultiplicativeNoise(multiplier=(0.9, 1.1), p=0.2),
            ], p=0.4),
            A.OneOf([
                A.GaussianBlur(blur_limit=(3, 5), p=0.3),
                A.MotionBlur(blur_limit=(3, 5), p=0.3),
                A.MedianBlur(blur_limit=3, p=0.2),
            ], p=0.3),
        ])

    def _build_weather(self):
        return A.Compose([
            A.OneOf([
                A.RandomShadow(p=0.3),
                A.RandomSunFlare(flare_roi=(0, 0, 1, 0.5), p=0.2),
            ], p=0.3),
        ])

    def apply(self, image: np.ndarray, bboxes: List[List[float]] = None, class_labels: List[int] = None) -> Dict[str, Any]:
        result = {"image": image, "bboxes": bboxes or [], "class_labels": class_labels or []}

        if self.enable_geometric and bboxes:
            try:
                transformed = self.geometric_transforms(
                    image=image, bboxes=bboxes, class_labels=class_labels or []
                )
                result["image"] = transformed["image"]
                result["bboxes"] = transformed["bboxes"]
            except Exception as e:
                logger.warning(f"Geometric augmentation failed: {e}")

        if self.enable_color:
            try:
                if bboxes and result["bboxes"]:
                    transformed = self.color_transforms(image=result["image"])
                else:
                    transformed = self.color_transforms(image=result["image"])
                result["image"] = transformed["image"]
            except Exception as e:
                logger.warning(f"Color augmentation failed: {e}")

        if self.enable_noise:
            try:
                transformed = self.noise_transforms(image=result["image"])
                result["image"] = transformed["image"]
            except Exception as e:
                logger.warning(f"Noise augmentation failed: {e}")

        if self.enable_weather:
            try:
                transformed = self.weather_transforms(image=result["image"])
                result["image"] = transformed["image"]
            except Exception as e:
                logger.warning(f"Weather augmentation failed: {e}")

        return result

    def apply_to_file(self, image_path: str, label_path: str = None, output_dir: str = None) -> Dict[str, str]:
        image = cv2.imread(image_path)
        if image is None:
            raise ValueError(f"Could not read image: {image_path}")
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

        bboxes = []
        class_labels = []
        if label_path and Path(label_path).exists():
            with open(label_path, 'r') as f:
                for line in f:
                    parts = line.strip().split()
                    if len(parts) >= 5:
                        class_labels.append(int(parts[0]))
                        bboxes.append([float(p) for p in parts[1:5]])

        result = self.apply(image, bboxes, class_labels)

        if output_dir:
            out_dir = Path(output_dir)
            out_dir.mkdir(parents=True, exist_ok=True)
            img_name = Path(image_path).stem + "_aug" + Path(image_path).suffix
            out_img = out_dir / img_name
            aug_bgr = cv2.cvtColor(result["image"], cv2.COLOR_RGB2BGR)
            cv2.imwrite(str(out_img), aug_bgr)

            if result["bboxes"]:
                out_label = out_dir / (Path(image_path).stem + "_aug.txt")
                with open(out_label, 'w') as f:
                    for cls, bbox in zip(result["class_labels"], result["bboxes"]):
                        f.write(f"{cls} {' '.join(f'{x:.6f}' for x in bbox)}\n")

            return {"image": str(out_img), "label": str(out_label) if result["bboxes"] else None}

        return {"image": result["image"], "bboxes": result["bboxes"], "class_labels": result["class_labels"]}


def augment_dataset(
    images_dir: str,
    labels_dir: str,
    output_dir: str,
    num_augmentations: int = 3,
    img_size: int = 640,
) -> int:
    augmenter = WeaponAugmentation(img_size=img_size)
    images_dir = Path(images_dir)
    labels_dir = Path(labels_dir)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    image_files = sorted(list(images_dir.glob("*.jpg")) + list(images_dir.glob("*.png")) + list(images_dir.glob("*.jpeg")))
    total_generated = 0

    for img_path in image_files:
        label_path = labels_dir / (img_path.stem + ".txt")
        for i in range(num_augmentations):
            try:
                result = augmenter.apply_to_file(
                    str(img_path),
                    str(label_path) if label_path.exists() else None,
                    str(output_dir)
                )
                if result and "image" in result:
                    aug_img = output_dir / (img_path.stem + f"_aug{i}" + img_path.suffix)
                    aug_lbl = output_dir / (img_path.stem + f"_aug{i}.txt")
                    if Path(result["image"]).exists():
                        Path(result["image"]).rename(aug_img)
                        if result.get("label") and Path(result["label"]).exists():
                            Path(result["label"]).rename(aug_lbl)
                    total_generated += 1
            except Exception as e:
                logger.warning(f"Augmentation failed for {img_path}: {e}")

    logger.info(f"Augmentation complete. Generated {total_generated} augmented samples in {output_dir}")
    return total_generated


def mosaic_augmentation(
    image_paths: List[str],
    label_paths: List[str],
    output_size: Tuple[int, int] = (640, 640),
    min_images: int = 4,
) -> Tuple[np.ndarray, List[List[float]]]:
    out_h, out_w = output_size
    mosaic = np.zeros((out_h, out_w, 3), dtype=np.uint8)
    all_bboxes = []
    all_labels = []

    cx, cy = out_w // 2, out_h // 2
    positions = [
        (0, 0, cx, cy),
        (cx, 0, out_w, cy),
        (0, cy, cx, out_h),
        (cx, cy, out_w, out_h),
    ]

    selected = random.sample(image_paths, min(min_images, len(image_paths)))
    selected_labels = label_paths[:len(selected)]

    for i, (img_path, lbl_path) in enumerate(zip(selected, selected_labels)):
        if i >= 4:
            break
        img = cv2.imread(img_path)
        if img is None:
            continue
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        x1, y1, x2, y2 = positions[i]
        seg_w, seg_h = x2 - x1, y2 - y1
        resized = cv2.resize(img, (seg_w, seg_h))
        mosaic[y1:y2, x1:x2] = resized

        if Path(lbl_path).exists():
            with open(lbl_path, 'r') as f:
                for line in f:
                    parts = line.strip().split()
                    if len(parts) >= 5:
                        cls = int(parts[0])
                        bx, by, bw, bh = float(parts[1]), float(parts[2]), float(parts[3]), float(parts[4])
                        abs_x = bx * seg_w + x1
                        abs_y = by * seg_h + y1
                        abs_w = bw * seg_w / out_w
                        abs_h = bh * seg_h / out_h
                        abs_xc = abs_x / out_w
                        abs_yc = abs_y / out_h
                        all_bboxes.append([abs_xc, abs_yc, abs_w, abs_h])
                        all_labels.append(cls)

    return mosaic, all_bboxes, all_labels


if __name__ == "__main__":
    import sys
    logging.basicConfig(level=logging.INFO)
    if len(sys.argv) >= 4:
        images_dir = sys.argv[1]
        labels_dir = sys.argv[2]
        output_dir = sys.argv[3]
        count = int(sys.argv[4]) if len(sys.argv) > 4 else 3
        augment_dataset(images_dir, labels_dir, output_dir, count)
    else:
        print("Usage: python augmentation.py <images_dir> <labels_dir> <output_dir> [num_augmentations]")

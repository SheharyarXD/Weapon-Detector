import sys
import os

# ── Block polars BEFORE ultralytics imports it ──────────────────────────────
# polars on i5-3470 crashes with illegal instruction (no AVX2).
# Ultralytics only uses polars to read a CSV — mock it so pandas is used instead.
from unittest.mock import MagicMock
import pandas as _pd

class _FakePolars(MagicMock):
    """Minimal polars shim: read_csv → pandas DataFrame passthrough."""
    def read_csv(self, path, *args, **kwargs):
        return _pd.read_csv(path)
    def __getattr__(self, name):
        return MagicMock()

sys.modules['polars'] = _FakePolars()
sys.modules['polars.series'] = MagicMock()
sys.modules['polars.dataframe'] = MagicMock()
sys.modules['polars._plr'] = MagicMock()
sys.modules['polars.internals'] = MagicMock()

# ── ENV vars ────────────────────────────────────────────────────────────────
os.environ["POLARS_SKIP_CPU_CHECK"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"

# ── Now safe to import everything else ──────────────────────────────────────
import gc
import faulthandler
import traceback
import torch

faulthandler.enable()
torch.set_num_threads(2)
gc.collect()

from ultralytics import YOLO

DATA = r"C:\Users\XD GAMING\Downloads\Kimi_Agent_Full Project Code Generation\app\datasets\weapon-dataset-for-yolov5\dataset\dataset\data.yaml"

print("=== Loading model ===", flush=True)
model = YOLO("yolov8n.pt")
print("=== Model loaded, starting full training ===", flush=True)

try:
    results = model.train(
        data=DATA,
        epochs=10,
        imgsz=360,
        batch=2,
        device="cpu",
        workers=0,
        project="runs/train",
        name="weapon_detector",
        exist_ok=True,
        verbose=True,
        patience=20,
        optimizer="Adam",
        lr0=0.001,
        augment=True,
        mosaic=1.0,
        cache=False,
        amp=False,
        plots=True,
        save=True,
    )
    print("=== Training complete! ===", flush=True)
    print(f"Weights saved to: {results.save_dir}", flush=True)

except Exception as e:
    print(f"=== ERROR: {type(e).__name__}: {e} ===", flush=True)
    traceback.print_exc()

finally:
    print("=== Script ended ===", flush=True)
    sys.stdout.flush()
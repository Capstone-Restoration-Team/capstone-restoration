import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from scripts.degrade import degrade


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", required=True)
    parser.add_argument("--data-root", required=True)
    parser.add_argument("--count", type=int, default=32)
    args = parser.parse_args()
    split = json.loads(Path(args.split).read_text())
    # Held-out validation gate, not final test data.
    paths = split["val"][: args.count]
    if len(paths) != args.count or args.count < 20:
        raise ValueError("Need at least 20 distinct validation photos")
    root = Path(args.data_root)
    clear = Path("evaluation/clean")
    degraded = Path("evaluation/degraded")
    clear.mkdir(parents=True, exist_ok=True)
    degraded.mkdir(parents=True, exist_ok=True)
    existing = list(clear.glob("*.png")) + list(degraded.glob("*.png"))
    if existing:
        raise ValueError("Use a new empty evaluation directory")
    for i, old in enumerate(paths):
        parts = Path(old).parts
        # Map the Kaggle path after the pristine folder to local root.
        tail = parts[parts.index("pristine") + 1 :]
        path = root.joinpath(*tail)
        image = Image.open(path).convert("RGB")
        y = np.asarray(image)
        h, w = y.shape[:2]
        y = cv2.copyMakeBorder(
            y,
            0,
            max(0, 256 - h),
            0,
            max(0, 256 - w),
            cv2.BORDER_REFLECT_101,
        )
        rng = np.random.default_rng(42 + i)
        h, w = y.shape[:2]
        a = int(rng.integers(h - 256 + 1))
        b = int(rng.integers(w - 256 + 1))
        y = y[a : a + 256, b : b + 256].astype(np.float32) / 255
        x = degrade(y, rng)
        name = f"{i:03}.png"
        Image.fromarray((y * 255).round().astype("uint8")).save(clear / name)
        Image.fromarray((x * 255).round().astype("uint8")).save(degraded / name)
    manifest = {"split": "val", "seed": 42, "count": len(paths)}
    Path("evaluation/manifest.json").write_text(json.dumps(manifest))


if __name__ == "__main__":
    main()

import hashlib
import json
import os
from pathlib import Path

import mlflow
import torch
from PIL import Image
from torch.nn import functional as F

from backend.inference import load_model, predict, to_tensor


def ssim(x, y):
    def avg(z):
        return F.avg_pool2d(z, 7, 1, 3, count_include_pad=False)

    a, b = avg(x), avg(y)
    vx = (avg(x * x) - a * a).clamp_min(0)
    vy = (avg(y * y) - b * b).clamp_min(0)
    cov = avg(x * y) - a * b
    return (
        (
            ((2 * a * b + 0.0001) * (2 * cov + 0.0009))
            / ((a * a + b * b + 0.0001) * (vx + vy + 0.0009))
        )
        .mean()
        .item()
    )


def psnr(x, y):
    mse = (x - y).square().mean().clamp_min(1e-10)
    return (-10 * torch.log10(mse)).item()


def main():
    model = load_model()
    clear = Path("evaluation/clean")
    degraded = Path("evaluation/degraded")
    paths = sorted(clear.glob("*.png"))
    if len(paths) < 20 or {p.name for p in paths} != {
        p.name for p in degraded.glob("*.png")
    }:
        raise ValueError("Missing or mismatched evaluation pairs")
    scores = dict(psnr_input=0.0, psnr_output=0.0, ssim_input=0.0, ssim_output=0.0)
    for path in paths:
        with Image.open(path) as ref, Image.open(degraded / path.name) as im:
            y, x = to_tensor(ref), to_tensor(im)
        if y.shape != x.shape:
            raise ValueError("Pair size mismatch")
        out = predict(model, x)
        scores["psnr_input"] += psnr(x, y)
        scores["psnr_output"] += psnr(out, y)
        scores["ssim_input"] += ssim(x, y)
        scores["ssim_output"] += ssim(out, y)
    scores = {k: v / len(paths) for k, v in scores.items()}
    scores["psnr_gain"] = scores["psnr_output"] - scores["psnr_input"]
    gain = float(os.getenv("MIN_GAIN", "2"))
    ssim_min = float(os.getenv("MIN_SSIM", "0.84"))
    mlflow.set_tracking_uri("sqlite:///mlflow.db")
    mlflow.set_experiment("Capstone-Restoration")
    with mlflow.start_run():
        digest = hashlib.sha256(Path("models/best.pt").read_bytes()).hexdigest()
        mlflow.log_params(
            {
                "model_sha256": digest,
                "images": len(paths),
                "min_gain": gain,
                "min_ssim": ssim_min,
            }
        )
        mlflow.log_metrics(scores)
        Path("metrics.json").write_text(json.dumps(scores, indent=2))
        print(scores)
        if scores["psnr_gain"] < gain or scores["ssim_output"] < ssim_min:
            raise ValueError("Model validation failed")


if __name__ == "__main__":
    main()

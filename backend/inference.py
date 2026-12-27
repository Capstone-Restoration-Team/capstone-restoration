from pathlib import Path

import numpy as np
import torch
from PIL import Image
from torch.nn import functional as F

from backend.model import RestoreNet

ROOT = Path(__file__).resolve().parents[1]


def load_model(path=ROOT / "models" / "best.pt"):
    model = RestoreNet()

    state = torch.load(path, map_location="cpu", weights_only=True)

    model.load_state_dict(state, strict=True)

    return model.eval()


def to_tensor(image):
    arr = np.asarray(image.convert("RGB"), dtype=np.float32) / 255

    return torch.from_numpy(arr).permute(2, 0, 1).unsqueeze(0)


@torch.inference_mode()
def predict(model, x):
    h, w = x.shape[-2:]

    x = F.pad(x, (0, (-w) % 16, 0, (-h) % 16), mode="replicate")

    y = model(x).clamp(0, 1)

    return y[:, :, :h, :w]


def restore(model, image):
    y = predict(model, to_tensor(image))

    arr = y[0].permute(1, 2, 0).numpy()

    return Image.fromarray((arr * 255).round().astype(np.uint8))

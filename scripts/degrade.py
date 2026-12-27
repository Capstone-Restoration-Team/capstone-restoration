import cv2
import numpy as np


def degrade(y, rng):
    x = y.copy()
    h, w = x.shape[:2]
    if rng.random() < 0.75:
        x += rng.normal(0, rng.uniform(0.01, 0.08), x.shape).astype(np.float32)
    if rng.random() < 0.45:
        k = int(rng.choice([3, 5, 7]))
        x = cv2.GaussianBlur(x, (k, k), rng.uniform(0.7, 2.0))
    if rng.random() < 0.5:
        x *= np.array(
            [1.0, rng.uniform(0.85, 1), rng.uniform(0.65, 0.95)],
            np.float32,
        )
    if rng.random() < 0.5:
        stain = np.zeros((h, w), np.float32)
        for _ in range(int(rng.integers(1, 5))):
            cv2.circle(
                stain,
                (int(rng.integers(w)), int(rng.integers(h))),
                int(rng.integers(4, 30)),
                1.0,
                -1,
            )
        x *= 1 - cv2.GaussianBlur(stain, (0, 0), 8)[..., None] * (rng.uniform(0.2, 0.6))
    if rng.random() < 0.4:
        fold = np.zeros((h, w), np.float32)
        cv2.line(fold, (int(rng.integers(w)), 0), (int(rng.integers(w)), h - 1), 1.0, 2)
        x += cv2.GaussianBlur(fold, (0, 0), 1.5)[..., None] * 0.4
    if rng.random() < 0.25:
        pts = np.array(
            [[int(rng.integers(w)), int(rng.integers(h))] for _ in range(3)], np.int32
        )
        cv2.polylines(x, [pts], False, (0.85, 0.85, 0.85), int(rng.integers(2, 8)))
    x = np.clip(x, 0, 1)
    if rng.random() < 0.6:
        bgr = cv2.cvtColor((x * 255).astype(np.uint8), cv2.COLOR_RGB2BGR)
        ok, buf = cv2.imencode(
            ".jpg", bgr, [cv2.IMWRITE_JPEG_QUALITY, int(rng.integers(40, 96))]
        )
        if ok:
            x = (
                cv2.cvtColor(cv2.imdecode(buf, 1), cv2.COLOR_BGR2RGB).astype(np.float32)
                / 255
            )
    return np.ascontiguousarray(x)

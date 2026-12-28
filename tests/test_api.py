import os
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from prometheus_client.parser import text_string_to_metric_families
from torch import nn

from backend import main as api


def image_bytes(fmt="PNG", size=(65, 67)):
    image = Image.new("RGB", size, (18, 107, 219))
    image.putpixel((0, 0), (220, 100, 15))
    buf = BytesIO()
    image.save(buf, format=fmt)
    return buf.getvalue()


def post_image(client, data, name="photo.png", mime="image/png"):
    return client.post("/api/restore", files={"file": (name, data, mime)})


@pytest.fixture
def ready_client(tmp_path, monkeypatch):
    checkpoint = tmp_path / "models" / "best.pt"
    checkpoint.parent.mkdir()
    checkpoint.touch()
    monkeypatch.setattr(api, "ROOT", tmp_path)
    monkeypatch.setattr(api, "load_model", lambda path: nn.Identity())
    with TestClient(api.app) as client:
        yield client


def test_home_serves_html(monkeypatch):
    monkeypatch.setattr(api, "load_model", lambda path: nn.Identity())
    with TestClient(api.app) as client:
        response = client.get("/")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert response.content.strip()


def test_health_with_model(ready_client):
    response = ready_client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "UP"}


def test_missing_checkpoint_disables_health_and_restoration(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "ROOT", tmp_path)
    with TestClient(api.app) as client:
        assert client.get("/health").status_code == 503
        assert post_image(client, image_bytes()).status_code == 503


@pytest.mark.parametrize(
    "fmt,name,mime",
    [("PNG", "photo.png", "image/png"), ("JPEG", "photo.jpg", "image/jpeg")],
)
def test_restore_returns_original_pixels_as_png(ready_client, fmt, name, mime):
    data = image_bytes(fmt)
    response = post_image(ready_client, data, name, mime)

    assert response.status_code == 200
    assert response.headers["content-type"].split(";")[0] == "image/png"
    assert response.headers["x-method"] == "model"
    with (
        Image.open(BytesIO(data)) as original,
        Image.open(BytesIO(response.content)) as out,
    ):
        assert out.format == "PNG"
        assert out.mode == "RGB"
        assert out.size == (65, 67)
        assert out.tobytes() == original.convert("RGB").tobytes()


def test_unreadable_image(ready_client):
    assert post_image(ready_client, b"invalid").status_code == 400


def test_missing_multipart_file(ready_client):
    assert ready_client.post("/api/restore").status_code == 422


def test_disallowed_image_format(ready_client):
    response = post_image(ready_client, image_bytes("GIF"), "photo.gif", "image/gif")
    assert response.status_code == 415


def test_excess_bytes(ready_client):
    response = post_image(ready_client, b"x" * (5 * 1024 * 1024 + 1))
    assert response.status_code == 413


@pytest.mark.parametrize("width,status", [(512, 200), (513, 413)])
def test_pixel_limit(ready_client, width, status):
    response = post_image(ready_client, image_bytes(size=(width, 512)))
    assert response.status_code == status


def restoration_metrics(client):
    response = client.get("/metrics")
    assert response.status_code == 200
    return {
        sample.name: sample.value
        for family in text_string_to_metric_families(response.text)
        for sample in family.samples
        if sample.name.startswith(("restorations_", "restoration_seconds_"))
    }


def test_success_increments_counter_and_histogram(ready_client):
    before = restoration_metrics(ready_client)
    assert post_image(ready_client, b"invalid").status_code == 400
    assert post_image(ready_client, image_bytes()).status_code == 200
    after = restoration_metrics(ready_client)

    assert "restoration_seconds_bucket" in after
    assert after["restorations_total"] == before["restorations_total"] + 1
    assert after["restoration_seconds_count"] == before["restoration_seconds_count"] + 1

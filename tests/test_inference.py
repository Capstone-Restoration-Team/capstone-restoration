from unittest.mock import Mock

import pytest
import torch
from PIL import Image
from torch import nn

from backend.inference import load_model, predict, restore, to_tensor
from backend.model import RestoreNet


def test_to_tensor_converts_rgb_pixels_to_normalized_nchw():
    image = Image.new("RGB", (2, 1))
    image.putdata([(0, 127, 255), (255, 64, 0)])
    expected = torch.tensor([[[[0, 255]], [[127, 64]], [[255, 0]]]]) / 255

    tensor = to_tensor(image)

    assert tensor.dtype == torch.float32
    torch.testing.assert_close(tensor, expected)


@pytest.mark.parametrize("height,width", [(16, 32), (17, 31), (1, 1)])
def test_predict_pads_to_multiple_of_16_and_crops_and_clamps(height, width):
    image = torch.linspace(-0.25, 1.25, 3 * height * width).reshape(1, 3, height, width)
    model = Mock(wraps=nn.Identity())

    result = predict(model, image)

    model.assert_called_once()
    padded = model.call_args.args[0]
    assert padded.shape[-2:] == ((height + 15) // 16 * 16, (width + 15) // 16 * 16)
    torch.testing.assert_close(padded[..., :height, :width], image)
    torch.testing.assert_close(padded[..., -1, :width], image[..., -1, :])
    torch.testing.assert_close(padded[..., :height, -1], image[..., :, -1])
    torch.testing.assert_close(padded[..., -1, -1], image[..., -1, -1])
    torch.testing.assert_close(result, image.clamp(0, 1))


def test_restore_preserves_grayscale_pixels_as_rgb():
    image = Image.new("L", (3, 2))
    image.putdata([0, 1, 63, 127, 254, 255])

    restored = restore(nn.Identity(), image)

    assert restored.mode == "RGB"
    assert restored.size == image.size
    assert restored.tobytes() == image.convert("RGB").tobytes()


def test_load_model_restores_checkpoint_and_runs_restorenet_on_cpu(tmp_path):
    checkpoint = tmp_path / "unit-model.pt"
    model = RestoreNet()
    bias = torch.tensor([0.125, -0.25, 0.5])
    with torch.no_grad():
        model.out.bias.copy_(bias)
    torch.save(model.state_dict(), checkpoint)

    loaded = load_model(checkpoint)
    image = torch.full((1, 3, 16, 32), 0.25)
    with torch.inference_mode():
        result = loaded(image)

    assert not loaded.training
    assert result.device.type == "cpu"
    torch.testing.assert_close(result, image + bias.view(1, 3, 1, 1))


def test_load_model_rejects_incomplete_checkpoint(tmp_path):
    checkpoint = tmp_path / "incomplete.pt"
    torch.save({}, checkpoint)

    with pytest.raises(RuntimeError, match="Missing key"):
        load_model(checkpoint)

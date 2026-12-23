"""Converts AdaFace ViT-B KP-RPE (CVLFace) to ONNX. Only needed after fine-tuning.

Run in a separate environment, the API itself does not need PyTorch:
  uv venv /tmp/export && uv pip install --python /tmp/export/bin/python \
      torch torchvision "timm<1.1" omegaconf easydict safetensors onnx pyyaml
  /tmp/export/bin/python scripts/export_kprpe.py <hugging-face-folder> models/adaface_kprpe_b.onnx

The folder is a download of minchul/cvlface_adaface_vit_base_kprpe_webface12m.
"""

import sys
import types
from pathlib import Path


def main() -> None:
    source, target = Path(sys.argv[1]).resolve(), sys.argv[2]
    sys.path.insert(0, str(source))
    # The original package runs "setup.py install --user" when its C++ op is missing.
    # Providing None here selects its pure-Python fallback and prevents that.
    name = "models.vit_kprpe.RPE.rpe_ops.rpe_index"
    stub = types.ModuleType(name)
    stub.RPEIndexFunction = None
    sys.modules[name] = stub

    import torch
    from models import get_model
    from omegaconf import OmegaConf

    model = get_model(OmegaConf.load(source / "pretrained_model/model.yaml"))
    weights = torch.load(
        source / "pretrained_model/model.pt", map_location="cpu", weights_only=True
    )
    model.load_state_dict(weights, strict=True)
    model.eval()
    # Batch size is fixed at 1: the exported graph does not support other sizes.
    example = (torch.randn(1, 3, 112, 112), torch.rand(1, 5, 2))
    with torch.no_grad():
        torch.onnx.export(
            model,
            example,
            target,
            input_names=["image", "keypoints"],
            output_names=["embedding"],
            opset_version=17,
            dynamo=False,
        )


if __name__ == "__main__":
    main()

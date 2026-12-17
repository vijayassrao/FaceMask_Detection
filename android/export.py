"""Export the pinned classifier as an INT8 mobile asset."""
import os
from pathlib import Path
import sys
import tempfile

os.environ["USE_TF"] = "0"
import torch
from onnxruntime.quantization import QuantType, quantize_dynamic
from transformers import SiglipForImageClassification
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from detector import prepare


class Logits(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.model = SiglipForImageClassification.from_pretrained(
            prepare() / "siglip", local_files_only=True, attn_implementation="eager"
        )

    def forward(self, pixels):
        return self.model(pixel_values=pixels).logits


if __name__ == "__main__":
    torch.set_num_threads(4)
    with tempfile.TemporaryDirectory() as temp:
        source = str(Path(temp) / "model.onnx")
        torch.onnx.export(Logits().eval(), torch.zeros(1, 3, 224, 224), source,
                          input_names=["pixels"], output_names=["logits"], opset_version=17)
        quantize_dynamic(source, "models/mask-int8.onnx", weight_type=QuantType.QUInt8,
                         op_types_to_quantize=["MatMul", "Gemm"])

from typing import Literal

import numpy as np
import onnxruntime as ort
import torch

onnx_model_path = "models/mlp.onnx"
ort_session = ort.InferenceSession(onnx_model_path)


def predict(age: int, sex: Literal["M", "F"], results: list[float]) -> bool:
    features = np.array([[age, int(sex == "F"), *results]], dtype=np.float32)
    ort_inputs = {"input": features}
    ort_outs = ort_session.run(None, ort_inputs)
    prediction = torch.sigmoid(torch.tensor(ort_outs[0])) > 0.5
    return bool(prediction)


if __name__ == "__main__":
    print(
        predict(
            age=23, sex="F", results=[58.75, 65.15, 76.28, 53.11, 67.18, 84.42, 104.53]
        )
    )

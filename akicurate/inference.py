from typing import Literal

import torch
import torch.nn as nn

# Hyperparameters
SEED = 0
LAST_K = 7
HIDDEN_SIZE = 32

torch.manual_seed(SEED)


class MLP(nn.Module):
    """A simple MLP for predicting AKI."""

    def __init__(self, input_size: int) -> None:
        super().__init__()
        self.input_size = input_size
        self.model = nn.Sequential(
            nn.Linear(self.input_size, HIDDEN_SIZE),
            nn.ReLU(),
            nn.Linear(HIDDEN_SIZE, HIDDEN_SIZE // 2),
            nn.ReLU(),
            nn.Linear(HIDDEN_SIZE // 2, 1),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.model(x)


model = MLP(input_size=LAST_K + 2)
model.load_state_dict(torch.load("models/model.pth", weights_only=True))
model.eval()


def predict(age: int, sex: Literal["M", "F"], results: list[float]) -> bool:
    features = torch.tensor([age, int(sex == "F"), *results], dtype=torch.float32)
    with torch.no_grad():
        prediction = torch.sigmoid(model(features)) > 0.5
    return bool(prediction)


if __name__ == "__main__":
    print(predict(age=30, sex="M", results=[1, 2, 3, 4, 5, 6, 7]))

import torch

from akicurate.inference import HIDDEN_SIZE, LAST_K, model, predict


def test_mlp_architecture():
    """Test the MLP model architecture"""
    input_size = LAST_K + 2  # age, sex, and LAST_K results

    # Test model structure
    assert isinstance(model.model[0], torch.nn.Linear)
    assert model.model[0].in_features == input_size
    assert model.model[0].out_features == HIDDEN_SIZE

    assert isinstance(model.model[2], torch.nn.Linear)
    assert model.model[2].out_features == HIDDEN_SIZE // 2

    assert isinstance(model.model[4], torch.nn.Linear)
    assert model.model[4].out_features == 1


def test_mlp_forward():
    """Test the forward pass of the MLP"""
    input_size = LAST_K + 2

    batch_size = 3
    x = torch.randn(batch_size, input_size)

    output = model(x)
    assert output.shape == (batch_size, 1)


def test_predict_valid_input():
    """Test predict function with valid inputs"""
    result = predict(
        age=23, sex="F", results=[58.75, 65.15, 76.28, 53.11, 67.18, 84.42, 104.53]
    )
    assert isinstance(result, bool)
    assert result is True


def test_predict_deterministic():
    """Test that predict gives consistent results for the same input"""
    result1 = predict(age=30, sex="M", results=[1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0])
    result2 = predict(age=30, sex="M", results=[1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0])
    assert result1 == result2

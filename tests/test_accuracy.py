import numpy as np

from app.score import score_batch


def reference_softmax(X):
    """Trusted float64 reference for ordinary softmax probabilities."""
    X = np.asarray(X, dtype=np.float64)
    shifted = X - np.max(X, axis=1, keepdims=True)
    exp_values = np.exp(shifted)
    return exp_values / np.sum(exp_values, axis=1, keepdims=True)


def test_accuracy_against_float64_reference():
    rng = np.random.default_rng(42)
    X = rng.normal(size=(1000, 10))

    actual = score_batch(X)
    expected = reference_softmax(X)

    relative_error = (
        np.abs(actual.astype(np.float64) - expected)
        / np.maximum(np.abs(expected), 1e-12)
    )
    max_error = float(np.max(relative_error))

    assert max_error <= 1e-6, (
        f"Maximum relative error {max_error:.8g} exceeds 1e-6"
    )

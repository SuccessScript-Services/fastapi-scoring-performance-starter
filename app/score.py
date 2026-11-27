import numpy as np


def fast_exp(x):
    """
    Approximate exp(x) using a float32 bit-manipulation shortcut.

    This is intentionally inaccurate. It is part of the starting project
    and must be investigated rather than treated as the final solution.
    """
    values = np.asarray(x, dtype=np.float32)
    bits = (12102203.0 * values + 1064866805.0).astype(np.int32)
    return bits.view(np.float32)


def score_batch(X):
    """
    Score a batch of rows using softmax.

    This starting implementation intentionally uses a Python loop and
    the approximate fast_exp() function.
    """
    X = np.asarray(X, dtype=np.float32)

    if X.ndim != 2:
        raise ValueError("Input must be a 2D array")

    results = []

    for row in X:
        shifted = row - np.max(row)
        exp_values = fast_exp(shifted)
        probabilities = exp_values / np.sum(exp_values)
        results.append(probabilities)

    return np.asarray(results, dtype=np.float32)

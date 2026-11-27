from fastapi import FastAPI, HTTPException
import numpy as np

from app.score import score_batch

app = FastAPI(title="Scoring Microservice", version="0.1.0")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/score")
def score(data: list[list[float]]):
    try:
        X = np.asarray(data, dtype=np.float32)
        if X.ndim != 2 or X.shape[0] == 0 or X.shape[1] == 0:
            raise ValueError("Input must be a non-empty 2D array")
        predictions = score_batch(X)
        return {"predictions": predictions.tolist()}
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

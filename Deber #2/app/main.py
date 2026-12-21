import hashlib
import json
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

import joblib
import pandas as pd
from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict, Field
from starlette.responses import JSONResponse

FEATURE_ORDER = [
    "city_pop",
    "amt",
    "month",
    "day",
    "hour",
    "minute",
    "weekday",
    "is_weekend",
    "age",
    "is_outlier_amt",
    "distance_km",
    "gender_encoded",
    "state_encoded",
    "zip_encoded",
    "job_encoded",
    "profile_encoded",
    "category_encoded",
]


class FraudTransaction(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    city_pop: int = Field(ge=0)
    amt: float = Field(ge=0)
    month: int = Field(ge=1, le=12)
    day: int = Field(ge=1, le=31)
    hour: int = Field(ge=0, le=23)
    minute: int = Field(ge=0, le=59)
    weekday: int = Field(ge=0, le=6)
    is_weekend: Literal[0, 1]
    age: int = Field(ge=0, le=120)
    is_outlier_amt: Literal[0, 1]
    distance_km: float = Field(ge=0)
    gender_encoded: int = Field(ge=0, le=1)
    state_encoded: int = Field(ge=0, le=39)
    zip_encoded: int = Field(ge=0, le=197)
    job_encoded: int = Field(ge=0, le=165)
    profile_encoded: int = Field(ge=0, le=8)
    category_encoded: int = Field(ge=0, le=13)


class FraudPrediction(BaseModel):
    fraude_predicho: Literal[0, 1]
    probabilidad_fraude: float = Field(ge=0, le=1)
    model_version: str


@asynccontextmanager
async def lifespan(app: FastAPI):
    release_dir = Path(
        os.getenv(
            "RELEASE_DIR",
            "release/DS-Fraud-Detection-Deber_2/v1",
        )
    )
    manifest = json.loads((release_dir / "manifest.json").read_text(encoding="utf-8"))
    model_path = release_dir / "xgb_smote_inference_pipeline.joblib"
    expected_hash = manifest["model"]["model_sha256"]
    actual_hash = hashlib.sha256(model_path.read_bytes()).hexdigest()
    if actual_hash != expected_hash:
        raise RuntimeError("La integridad del artefacto del modelo no coincide")

    model = joblib.load(model_path)
    model_features = list(model.feature_names_in_)
    if model_features != FEATURE_ORDER:
        raise RuntimeError("El esquema del modelo no coincide con el contrato de la API")
    if 1 not in model.classes_:
        raise RuntimeError("El modelo no tiene la clase positiva de fraude (1)")

    app.state.model = model
    app.state.model_version = str(manifest["model"]["version"])
    yield


app = FastAPI(
    title="Fraud Detection API",
    version="1.0.0",
    lifespan=lifespan,
)


@app.exception_handler(RequestValidationError)
async def handle_request_validation_error(
    _request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    errors = [
        {key: value for key, value in error.items() if key != "input"}
        for error in exc.errors()
    ]
    return JSONResponse(
        status_code=422,
        content={"detail": jsonable_encoder(errors)},
    )


@app.get("/health")
def health():
    return {"status": "ok", "model_version": app.state.model_version}


@app.post("/predict", response_model=FraudPrediction)
def predict(transaction: FraudTransaction):
    frame = pd.DataFrame(
        [transaction.model_dump()],
        columns=FEATURE_ORDER,
    )
    model = app.state.model
    prediction = int(model.predict(frame)[0])
    positive_class_index = list(model.classes_).index(1)
    probability = float(model.predict_proba(frame)[0, positive_class_index])
    return FraudPrediction(
        fraude_predicho=prediction,
        probabilidad_fraude=probability,
        model_version=app.state.model_version,
    )

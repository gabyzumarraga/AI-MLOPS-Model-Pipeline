import hashlib, json, os
from pathlib import Path
from contextlib import asynccontextmanager
from typing import Literal
import joblib
import pandas as pd
from fastapi import FastAPI
from pydantic import BaseModel, Field, ConfigDict

class Customer(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    tenure_months: int = Field(ge=1, le=73)
    monthly_charges: float = Field(ge=0)
    support_calls: int = Field(ge=0)
    contract_type: Literal['Mensual','Anual','Bianual']
    payment_method: Literal['Tarjeta','Transferencia','Efectivo']
    internet_service: Literal['Fibra','DSL','Sin internet']

class Prediction(BaseModel):
    churn: int
    probability: float
    model_version: str

@asynccontextmanager
async def lifespan(app):
    root = Path(os.getenv('RELEASE_DIR','release'))
    manifest = json.loads((root/'manifest.json').read_text())
    model_path = root/'churn_pipeline.joblib'
    if hashlib.sha256(model_path.read_bytes()).hexdigest() != manifest['model_sha256']:
        raise RuntimeError('Integridad del modelo inválida')
    app.state.model = joblib.load(model_path) # solo artefactos confiables
    app.state.version = manifest['model_version']
    yield

app = FastAPI(title='Churn API', version='1.0.0', lifespan=lifespan)

@app.get('/health')
def health():
    return {'status':'ok','model_version':app.state.version}

@app.post('/predict', response_model=Prediction)
def predict(customer: Customer):
    frame = pd.DataFrame([customer.model_dump()])
    model = app.state.model
    return Prediction(churn=int(model.predict(frame)[0]),
        probability=float(model.predict_proba(frame)[0, list(model.classes_).index(1)]),
        model_version=app.state.version)

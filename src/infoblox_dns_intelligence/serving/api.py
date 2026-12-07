"""FastAPI batch inference service for the DNS behaviour model."""
from __future__ import annotations

from functools import lru_cache
import os
from pathlib import Path
import ipaddress
from typing import Any

import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator

from infoblox_dns_intelligence.ml.model import load_model, predict as score_features


class DNSFeatureRecord(BaseModel):
    """One aggregated client/time-window feature vector."""
    client_ip: str
    window_start: str
    query_count: int = Field(ge=0)
    unique_domains: int = Field(ge=0)
    unique_query_types: int = Field(ge=0)
    servfail_count: int = Field(ge=0)
    nxdomain_count: int = Field(ge=0)
    refused_count: int = Field(ge=0)
    failure_ratio: float = Field(ge=0, le=1)
    unique_domain_ratio: float = Field(ge=0, le=1)
    mean_domain_length: float = Field(ge=0)
    max_domain_length: float = Field(ge=0)
    mean_subdomain_depth: float = Field(ge=0)
    max_subdomain_depth: float = Field(ge=0)
    mean_label_length: float = Field(ge=0)
    max_label_length: float = Field(ge=0)
    mean_qname_entropy: float = Field(ge=0)
    max_qname_entropy: float = Field(ge=0)
    numeric_label_ratio: float = Field(ge=0, le=1)
    long_label_ratio: float = Field(ge=0, le=1)
    txt_query_ratio: float = Field(ge=0, le=1)
    aaaa_query_ratio: float = Field(ge=0, le=1)
    repeated_query_ratio: float = Field(ge=0, le=1)
    queries_per_second: float = Field(ge=0)

    @field_validator("client_ip")
    @classmethod
    def validate_client_ip(cls, value: str) -> str:
        return str(ipaddress.ip_address(value))

    @field_validator("window_start")
    @classmethod
    def validate_window_start(cls, value: str) -> str:
        from datetime import datetime

        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            raise ValueError("window_start must include a timezone")
        return parsed.isoformat()


class PredictionRequest(BaseModel):
    instances: list[DNSFeatureRecord] = Field(min_length=1, max_length=5000)


def create_app(model_path: str | Path | None = None) -> FastAPI:
    """Create an app; model path defaults to MODEL_PATH or artifacts/model.joblib."""
    path = Path(model_path or os.getenv("MODEL_PATH", "artifacts/model.joblib")).resolve()
    app = FastAPI(
        title="Infoblox DNS Intelligence API",
        version="0.1.0",
        description="Batch DNS client behavioural anomaly scoring.",
    )

    @lru_cache(maxsize=1)
    def get_model():
        try:
            return load_model(path)
        except Exception as exc:
            raise HTTPException(status_code=503, detail="Model is not available") from exc

    @app.get("/health")
    def health() -> dict[str, Any]:
        return {
            "status": "ready" if path.is_file() else "not_ready",
            "model_available": path.is_file(),
        }

    @app.post("/predict")
    def predict(request: PredictionRequest) -> dict[str, Any]:
        if not path.is_file():
            raise HTTPException(status_code=503, detail="Model is not available")
        frame = pd.DataFrame([instance.model_dump() for instance in request.instances])
        scored = score_features(get_model(), frame)
        return {"predictions": scored.to_dict(orient="records")}

    return app


app = create_app()

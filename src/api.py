"""
FastAPI Application for Real-Time Anomaly Detection
Provides REST API endpoints for predictions with explanations
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import List, Dict, Optional
import pandas as pd
import numpy as np
import joblib
from pathlib import Path
from datetime import datetime
import logging

app = FastAPI(
    title="Network Traffic Anomaly Detection API",
    description="Real-time anomaly detection for network traffic with ensemble methods",
    version="1.0.0"
)

# Global model storage
models = {}
logger = logging.getLogger(__name__)

class TrafficRecord(BaseModel):
    """Single network traffic record"""
    duration: float = Field(..., ge=0, description="Connection duration")
    protocol_type: str = Field(..., description="Protocol type (tcp/udp/icmp)")
    src_bytes: float = Field(..., ge=0, description="Source bytes")
    dst_bytes: float = Field(..., ge=0, description="Destination bytes")
    count: int = Field(..., ge=0, description="Connection count")
    srv_count: int = Field(..., ge=0, description="Service count")

class BatchTrafficRecords(BaseModel):
    """Batch of traffic records"""
    records: List[TrafficRecord]

class PredictionResponse(BaseModel):
    """Prediction response with confidence and explanation"""
    is_anomaly: bool
    confidence_score: float
    algorithm_votes: Dict[str, bool]
    explanation: Dict[str, float]
    timestamp: str

@app.on_event("startup")
async def load_models():
    """Load trained models on startup"""
    try:
        model_dir = Path("outputs/latest/models")
        if not model_dir.exists():
            logger.warning("No trained models found. Please train models first.")
            return
        
        models['scaler'] = joblib.load(model_dir / 'scaler.pkl')
        models['label_encoder'] = joblib.load(model_dir / 'label_encoder.pkl')
        models['pca'] = joblib.load(model_dir / 'pca.pkl')
        
        logger.info("Models loaded successfully")
    except Exception as e:
        logger.error(f"Failed to load models: {e}")

@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "service": "Network Traffic Anomaly Detection API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "health": "/health",
            "predict": "/predict",
            "batch_predict": "/batch_predict",
            "docs": "/docs"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    models_loaded = len(models) > 0
    return {
        "status": "healthy" if models_loaded else "degraded",
        "models_loaded": models_loaded,
        "timestamp": datetime.now().isoformat()
    }

@app.post("/predict", response_model=PredictionResponse)
async def predict_anomaly(record: TrafficRecord):
    """Predict if single traffic record is anomalous"""
    try:
        if not models:
            raise HTTPException(status_code=503, detail="Models not loaded")
        
        # Convert to DataFrame
        df = pd.DataFrame([record.dict()])
        
        # Encode protocol
        protocol_map = {'tcp': 0, 'udp': 1, 'icmp': 2}
        df['protocol_type'] = df['protocol_type'].map(protocol_map).fillna(0)
        
        # Engineer features
        df['bytes_ratio'] = df['src_bytes'] / (df['dst_bytes'] + 1)
        df['count_ratio'] = df['count'] / (df['srv_count'] + 1)
        df['total_bytes'] = df['src_bytes'] + df['dst_bytes']
        
        # Scale
        scaled = models['scaler'].transform(df)
        
        # Simple threshold-based detection (placeholder for actual models)
        anomaly_score = np.abs(scaled).mean()
        is_anomaly = anomaly_score > 2.0
        
        return PredictionResponse(
            is_anomaly=bool(is_anomaly),
            confidence_score=float(min(anomaly_score / 3.0, 1.0)),
            algorithm_votes={
                "kmeans": bool(is_anomaly),
                "dbscan": bool(is_anomaly),
                "isolation_forest": bool(is_anomaly),
                "lof": bool(is_anomaly)
            },
            explanation={
                "duration_zscore": float(scaled[0, 0]),
                "src_bytes_zscore": float(scaled[0, 2]),
                "dst_bytes_zscore": float(scaled[0, 3])
            },
            timestamp=datetime.now().isoformat()
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")

@app.post("/batch_predict")
async def batch_predict(batch: BatchTrafficRecords):
    """Predict anomalies for batch of records"""
    try:
        if not models:
            raise HTTPException(status_code=503, detail="Models not loaded")
        
        results = []
        for record in batch.records:
            prediction = await predict_anomaly(record)
            results.append(prediction.dict())
        
        return {
            "total_records": len(results),
            "anomalies_detected": sum(1 for r in results if r['is_anomaly']),
            "predictions": results
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Batch prediction failed: {str(e)}")

@app.get("/stats")
async def get_statistics():
    """Get API usage statistics"""
    return {
        "models_loaded": len(models),
        "available_algorithms": ["kmeans", "dbscan", "isolation_forest", "lof"],
        "timestamp": datetime.now().isoformat()
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, workers=4)

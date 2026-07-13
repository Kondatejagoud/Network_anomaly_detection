# User Guide

## Table of Contents
1. [Getting Started](#getting-started)
2. [Running Detection](#running-detection)
3. [Understanding Results](#understanding-results)
4. [Using the API](#using-the-api)
5. [Configuration](#configuration)
6. [Troubleshooting](#troubleshooting)

## Getting Started

### Installation

```bash
# Clone and setup
git clone <repository>
cd anomalynew
pip install -r requirements.txt
```

### Quick Test

```bash
# Generate test data
python src/data_generator.py

# Run detection
python src/anomaly_detector.py
```

## Running Detection

### Basic Usage

```bash
python src/anomaly_detector.py
```

**What happens:**
1. Loads data from `anomaly/dataset.csv`
2. Engineers new features
3. Optimizes hyperparameters
4. Runs 4 detection algorithms
5. Combines results with ensemble voting
6. Generates visualizations and reports
7. Saves everything to `outputs/<timestamp>/`

### Custom Data File

Edit `config/config.yaml`:
```yaml
data:
  input_file: "path/to/your/data.csv"
```

**Required CSV format:**
```csv
duration,protocol_type,src_bytes,dst_bytes,count,srv_count
0,tcp,181,5450,2,2
50,tcp,0,0,5000,5000
```

### Batch Processing

```python
from pathlib import Path
from src.anomaly_detector import AnomalyDetectionPipeline

pipeline = AnomalyDetectionPipeline(Path('config/config.yaml'))

# Process multiple files
for data_file in Path('data/').glob('*.csv'):
    results = pipeline.run_pipeline(data_file)
    print(f"Processed {data_file}: {results['ensemble_anomaly'].sum()} anomalies")
```

## Understanding Results

### Output Files

After running, check `outputs/<timestamp>/`:

```
outputs/20240115_103000/
├── final_results.csv              # Complete results with all predictions
├── comprehensive_analysis.png     # 6-panel visualization
├── anomaly_explanations.csv       # Why each anomaly was flagged
├── kmeans_optimization.csv        # K-Means hyperparameter results
├── dbscan_optimization.csv        # DBSCAN hyperparameter results
├── kdistance_graph.png           # DBSCAN eps selection guide
├── summary.yaml                   # Performance summary
└── models/                        # Trained model artifacts
    ├── scaler.pkl
    ├── label_encoder.pkl
    └── pca.pkl
```

### Reading final_results.csv

**Key Columns:**

| Column | Meaning | Values |
|--------|---------|--------|
| `kmeans_anomaly` | K-Means detection | 0=normal, 1=anomaly |
| `dbscan_anomaly` | DBSCAN detection | 0=normal, 1=anomaly |
| `iso_forest_anomaly` | Isolation Forest | 0=normal, 1=anomaly |
| `lof_anomaly` | LOF detection | 0=normal, 1=anomaly |
| `anomaly_votes` | Algorithms agreeing | 0-4 |
| `ensemble_anomaly` | Final decision | 0=normal, 1=anomaly |
| `confidence_score` | Confidence level | 0.0-1.0 |

**Example:**
```csv
duration,protocol_type,src_bytes,dst_bytes,count,srv_count,anomaly_votes,ensemble_anomaly,confidence_score
50,tcp,0,0,5000,5000,4,1,1.0
2,tcp,200,1500,5,5,0,0,0.0
```

**Interpretation:**
- Row 1: All 4 algorithms agree (votes=4) → High confidence anomaly
- Row 2: No algorithms flagged (votes=0) → Normal traffic

### Understanding Visualizations

**comprehensive_analysis.png** shows 6 plots:

1. **K-Means Detection** (top-left)
   - Green dots: Normal traffic
   - Red X: K-Means anomalies
   
2. **DBSCAN Detection** (top-middle)
   - Blue dots: Normal traffic
   - Orange X: DBSCAN anomalies (noise points)
   
3. **Isolation Forest** (top-right)
   - Cyan dots: Normal traffic
   - Purple X: Isolation Forest anomalies
   
4. **LOF Detection** (bottom-left)
   - Lime dots: Normal traffic
   - Brown X: Local outliers
   
5. **Ensemble Confidence** (bottom-middle)
   - Color gradient: Red (high confidence anomaly) → Green (normal)
   - Shows agreement level across algorithms
   
6. **Vote Distribution** (bottom-right)
   - Histogram showing how many records got 0, 1, 2, 3, or 4 votes
   - Helps understand detection consensus

### Anomaly Explanations

**anomaly_explanations.csv** shows why each anomaly was flagged:

```csv
index,duration_value,duration_zscore,src_bytes_value,src_bytes_zscore,count_value,count_zscore
45,50,3.2,0,-2.1,5000,4.8
```

**Reading z-scores:**
- **|z| > 3**: Extreme outlier (99.7% confidence)
- **|z| > 2**: Strong outlier (95% confidence)
- **|z| > 1**: Moderate outlier (68% confidence)

**Example interpretation:**
- `duration_zscore=3.2`: Duration is 3.2 standard deviations above normal
- `src_bytes_zscore=-2.1`: Source bytes is 2.1 std devs below normal
- `count_zscore=4.8`: Connection count is 4.8 std devs above normal

**Conclusion:** This is likely a DoS attack (high count, low bytes, long duration)

### Summary Report

**summary.yaml** provides overview:

```yaml
timestamp: '20240115_103000'
total_records: 82
kmeans_anomalies: 12
dbscan_anomalies: 15
iso_forest_anomalies: 8
lof_anomalies: 10
ensemble_anomalies: 7
high_confidence_anomalies: 5
anomaly_rate: 0.085
```

**Key metrics:**
- `ensemble_anomalies`: Final count (most reliable)
- `high_confidence_anomalies`: 3+ algorithms agree
- `anomaly_rate`: Percentage of traffic flagged (8.5% in this example)

## Using the API

### Starting the Server

```bash
python src/api.py
```

Server runs on `http://localhost:8000`

### API Endpoints

#### 1. Health Check

```bash
curl http://localhost:8000/health
```

Response:
```json
{
  "status": "healthy",
  "models_loaded": true,
  "timestamp": "2024-01-15T10:30:00"
}
```

#### 2. Single Prediction

```bash
curl -X POST "http://localhost:8000/predict" \
  -H "Content-Type: application/json" \
  -d '{
    "duration": 50,
    "protocol_type": "tcp",
    "src_bytes": 0,
    "dst_bytes": 0,
    "count": 5000,
    "srv_count": 5000
  }'
```

Response:
```json
{
  "is_anomaly": true,
  "confidence_score": 0.85,
  "algorithm_votes": {
    "kmeans": true,
    "dbscan": true,
    "isolation_forest": true,
    "lof": false
  },
  "explanation": {
    "duration_zscore": 2.3,
    "src_bytes_zscore": -1.5,
    "dst_bytes_zscore": -1.8
  },
  "timestamp": "2024-01-15T10:30:00"
}
```

#### 3. Batch Prediction

```bash
curl -X POST "http://localhost:8000/batch_predict" \
  -H "Content-Type: application/json" \
  -d '{
    "records": [
      {
        "duration": 2,
        "protocol_type": "tcp",
        "src_bytes": 200,
        "dst_bytes": 1500,
        "count": 5,
        "srv_count": 5
      },
      {
        "duration": 50,
        "protocol_type": "tcp",
        "src_bytes": 0,
        "dst_bytes": 0,
        "count": 5000,
        "srv_count": 5000
      }
    ]
  }'
```

Response:
```json
{
  "total_records": 2,
  "anomalies_detected": 1,
  "predictions": [...]
}
```

### Python Client Example

```python
import requests

# Single prediction
response = requests.post(
    'http://localhost:8000/predict',
    json={
        'duration': 50,
        'protocol_type': 'tcp',
        'src_bytes': 0,
        'dst_bytes': 0,
        'count': 5000,
        'srv_count': 5000
    }
)

result = response.json()
if result['is_anomaly']:
    print(f"⚠️ ANOMALY DETECTED (confidence: {result['confidence_score']:.2f})")
    print(f"Votes: {sum(result['algorithm_votes'].values())}/4")
else:
    print("✓ Normal traffic")
```

## Configuration

### Key Settings

**config/config.yaml:**

```yaml
# Adjust detection sensitivity
ensemble:
  voting_threshold: 3  # Lower = more sensitive (2-4 recommended)

# Hyperparameter ranges
models:
  kmeans:
    n_clusters: [2, 3, 4]  # Add more to test
  dbscan:
    eps: [1.0, 1.5, 2.0]   # Adjust based on k-distance graph

# Feature engineering
feature_engineering:
  create_ratios: true      # Disable if causing issues
  create_interactions: true
  create_statistical: true

# Performance
performance:
  use_parallel: true       # Disable on single-core systems
  n_jobs: -1              # Number of CPU cores (-1 = all)
```

### Tuning for Your Data

**If too many false positives:**
```yaml
ensemble:
  voting_threshold: 4  # Require all algorithms to agree
```

**If missing anomalies:**
```yaml
ensemble:
  voting_threshold: 2  # More sensitive
models:
  isolation_forest:
    contamination: 0.15  # Expect 15% anomalies
```

**For faster processing:**
```yaml
models:
  kmeans:
    n_clusters: [2, 3]  # Test fewer options
  dbscan:
    eps: [1.5]          # Single value
    min_samples: [5]
```

## Troubleshooting

### Issue: "No module named 'src'"

**Solution:**
```bash
# Add to PYTHONPATH
export PYTHONPATH="${PYTHONPATH}:$(pwd)"  # Linux/Mac
set PYTHONPATH=%PYTHONPATH%;%CD%          # Windows
```

### Issue: "Models not loaded" in API

**Solution:**
```bash
# Train models first
python src/anomaly_detector.py

# Create symlink to latest
cd outputs
mklink /D latest 20240115_103000  # Windows
ln -s 20240115_103000 latest      # Linux/Mac
```

### Issue: All traffic flagged as anomalies

**Cause:** Insufficient normal traffic in training data

**Solution:**
1. Ensure training data is mostly normal traffic (>80%)
2. Increase `voting_threshold` to 4
3. Adjust contamination parameter:
```yaml
models:
  isolation_forest:
    contamination: 0.05  # Expect only 5% anomalies
```

### Issue: No anomalies detected

**Cause:** Detection too conservative

**Solution:**
1. Lower `voting_threshold` to 2
2. Check k-distance graph for better DBSCAN eps
3. Increase contamination:
```yaml
models:
  isolation_forest:
    contamination: 0.2  # Expect 20% anomalies
```

### Issue: High memory usage

**Solution:**
```yaml
performance:
  batch_size: 500      # Reduce from 1000
  enable_caching: false
```

### Issue: Slow processing

**Solution:**
```yaml
performance:
  use_parallel: true
  n_jobs: -1

models:
  kmeans:
    n_clusters: [2]    # Test single value
  dbscan:
    eps: [1.5]
    min_samples: [5]
```

### Issue: "FileNotFoundError: dataset.csv"

**Solution:**
```yaml
# Update config with absolute path
data:
  input_file: "C:/full/path/to/dataset.csv"
```

### Issue: Poor visualization quality

**Solution:**
```yaml
visualization:
  dpi: 300           # Increase from 100
  figsize: [12, 10]  # Larger plots
```

## Best Practices

### 1. Training Data Quality
- Use at least 100 records
- Ensure 80%+ is normal traffic
- Include diverse traffic patterns
- Remove duplicates

### 2. Regular Retraining
- Retrain weekly with new data
- Monitor drift detection alerts
- Update when performance degrades

### 3. Threshold Tuning
- Start with `voting_threshold: 3`
- Adjust based on false positive rate
- Document changes and results

### 4. Monitoring
- Check logs daily: `logs/anomaly_detection_*.log`
- Review anomaly rate trends
- Investigate high-confidence anomalies first

### 5. Integration
- Send alerts to SIEM
- Log anomalies to database
- Create dashboards for visualization

## Getting Help

**Check logs:**
```bash
tail -f logs/anomaly_detection_$(date +%Y%m%d).log
```

**Enable debug logging:**
```yaml
logging:
  level: "DEBUG"
```

**Test with synthetic data:**
```bash
python src/data_generator.py
python src/anomaly_detector.py
```

**Contact:**
- GitHub Issues: <repository>/issues
- Email: support@example.com
- Documentation: docs/

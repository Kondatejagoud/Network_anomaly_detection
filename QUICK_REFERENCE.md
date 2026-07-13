# ⚡ QUICK REFERENCE CARD

## 🚀 Common Commands

### Run Detection
```bash
python src\anomaly_detector.py
```

### Start API
```bash
python src\api.py
# Access: http://localhost:8000/docs
```

### Run Tests
```bash
pytest tests\ -v --cov=src
```

### Generate Test Data
```bash
python src\data_generator.py
```

### Docker Run
```bash
docker-compose up -d
```

## 📁 Key Files

| File | Purpose |
|------|---------|
| `src/anomaly_detector.py` | Main detection pipeline |
| `src/api.py` | REST API server |
| `config/config.yaml` | All settings |
| `outputs/<timestamp>/final_results.csv` | Detection results |
| `outputs/<timestamp>/comprehensive_analysis.png` | Visualizations |
| `logs/anomaly_detection_*.log` | Execution logs |

## 🎯 Key Concepts

### Confidence Levels
- **4 votes**: Very high confidence (investigate immediately)
- **3 votes**: High confidence (priority review)
- **2 votes**: Medium confidence (monitor)
- **1 vote**: Low confidence (likely false positive)

### Z-Score Interpretation
- **|z| > 3**: Extreme outlier (99.7% confidence)
- **|z| > 2**: Strong outlier (95% confidence)
- **|z| > 1**: Moderate outlier (68% confidence)

### Algorithms
1. **K-Means**: Minority cluster detection
2. **DBSCAN**: Density-based outliers
3. **Isolation Forest**: Tree-based anomalies
4. **LOF**: Local density deviation

## ⚙️ Configuration Quick Tweaks

### More Sensitive (catch more)
```yaml
ensemble:
  voting_threshold: 2
models:
  isolation_forest:
    contamination: 0.15
```

### More Conservative (fewer false positives)
```yaml
ensemble:
  voting_threshold: 4
models:
  isolation_forest:
    contamination: 0.05
```

### Faster Processing
```yaml
models:
  kmeans:
    n_clusters: [2]
  dbscan:
    eps: [1.5]
    min_samples: [5]
performance:
  use_parallel: true
```

## 🔍 Troubleshooting

| Problem | Solution |
|---------|----------|
| Import errors | `pip install -r requirements.txt` |
| File not found | Check you're in project root |
| Too many anomalies | Increase `voting_threshold` to 4 |
| No anomalies | Decrease `voting_threshold` to 2 |
| Slow processing | Enable `use_parallel: true` |
| High memory | Reduce `batch_size` |

## 📊 Output Files

```
outputs/<timestamp>/
├── final_results.csv              # All predictions
├── comprehensive_analysis.png     # 6-panel visualization
├── anomaly_explanations.csv       # Why flagged
├── kmeans_optimization.csv        # K-Means tuning
├── dbscan_optimization.csv        # DBSCAN tuning
├── kdistance_graph.png           # DBSCAN eps guide
├── summary.yaml                   # Metrics summary
└── models/                        # Trained models
```

## 🌐 API Endpoints

```bash
# Health check
GET http://localhost:8000/health

# Single prediction
POST http://localhost:8000/predict
{
  "duration": 50,
  "protocol_type": "tcp",
  "src_bytes": 0,
  "dst_bytes": 0,
  "count": 5000,
  "srv_count": 5000
}

# Batch prediction
POST http://localhost:8000/batch_predict
{
  "records": [...]
}

# API docs
GET http://localhost:8000/docs
```

## 📚 Documentation

- **README.md** - Project overview
- **EXECUTION_GUIDE.md** - Getting started
- **docs/USER_GUIDE.md** - Detailed usage
- **docs/DEPLOYMENT.md** - Deploy anywhere
- **docs/COST_ANALYSIS.md** - ROI calculator
- **docs/EXAMPLES.md** - Code examples

## 💰 Cost Estimates (Monthly)

| Platform | Service | Cost |
|----------|---------|------|
| Local | Docker | $0 |
| GCP | Cloud Run | $5-40 |
| AWS | Fargate | $80-120 |
| AWS | EC2 | $87 |

## 🧪 Testing

```bash
# All tests
pytest tests/ -v

# With coverage
pytest tests/ --cov=src --cov-report=html

# Specific test
pytest tests/test_anomaly_detector.py::TestAnomalyDetection -v
```

## 🐳 Docker Commands

```bash
# Build
docker build -t anomaly-detector -f deployment/Dockerfile .

# Run
docker run -d -p 8000:8000 anomaly-detector

# Compose
docker-compose up -d

# Stop
docker-compose down

# Logs
docker logs anomaly-detector
```

## 📈 Performance Benchmarks

| Records | Time | Memory |
|---------|------|--------|
| 100 | 0.5s | 150 MB |
| 1,000 | 2s | 200 MB |
| 10,000 | 15s | 500 MB |
| 100,000 | 2min | 2 GB |

## 🎯 Typical Workflow

1. **Train**: `python src\anomaly_detector.py`
2. **Review**: Check `outputs/<timestamp>/`
3. **Tune**: Edit `config/config.yaml`
4. **Retrain**: Run detection again
5. **Deploy**: `docker-compose up -d`
6. **Monitor**: Check logs and metrics

## 🔐 Security Checklist

- [ ] Use secrets management
- [ ] Enable HTTPS/TLS
- [ ] Add API authentication
- [ ] Configure firewalls
- [ ] Enable audit logging
- [ ] Regular updates

## 📞 Quick Help

**Logs**: `logs/anomaly_detection_*.log`
**Config**: `config/config.yaml`
**Results**: `outputs/<timestamp>/`
**Docs**: `docs/` directory

## 🎓 Learning Path

1. **Day 1**: Run detection, view results
2. **Day 2**: Understand outputs
3. **Day 3**: Customize config
4. **Day 4**: Test API
5. **Day 5**: Generate test data
6. **Week 2**: Advanced features
7. **Week 3**: Integration
8. **Week 4**: Deployment

## ⚡ Power User Tips

1. Use `run.bat` for quick access
2. Check k-distance graph for DBSCAN tuning
3. Focus on high-confidence anomalies first
4. Retrain weekly or when drift detected
5. Monitor anomaly rate trends
6. Document confirmed anomalies
7. Use synthetic data for testing
8. Enable parallel processing for speed

## 🏆 Success Metrics

- ✅ Detection runs in < 1 minute
- ✅ 5-10 anomalies detected (typical)
- ✅ Visualizations generated
- ✅ API responds to requests
- ✅ Tests pass (20+ tests)
- ✅ No errors in logs

---

**Keep this card handy for quick reference! 📌**

**For detailed info, see full documentation in docs/ directory.**

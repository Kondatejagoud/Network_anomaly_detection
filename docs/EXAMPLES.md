# Example Usage Notebook

## Quick Start Examples

### 1. Basic Detection

```python
from pathlib import Path
from src.anomaly_detector import AnomalyDetectionPipeline

# Initialize pipeline
config_path = Path('config/config.yaml')
data_path = Path('anomaly/dataset.csv')

pipeline = AnomalyDetectionPipeline(config_path)
results = pipeline.run_pipeline(data_path)

# View summary
print(f"Total records: {len(results)}")
print(f"Anomalies detected: {results['ensemble_anomaly'].sum()}")
print(f"High confidence: {(results['anomaly_votes'] >= 3).sum()}")
```

### 2. Custom Data Processing

```python
import pandas as pd
from src.anomaly_detector import AnomalyDetectionPipeline

# Load your data
data = pd.read_csv('your_data.csv')

# Initialize pipeline
pipeline = AnomalyDetectionPipeline(Path('config/config.yaml'))

# Preprocess
scaled_data, processed_data = pipeline.preprocess_data(data)

# Detect anomalies
results = pipeline.detect_anomalies(scaled_data, processed_data)

# Ensemble voting
results = pipeline.ensemble_voting(results)

# View results
anomalies = results[results['ensemble_anomaly'] == 1]
print(f"Found {len(anomalies)} anomalies")
print(anomalies[['duration', 'src_bytes', 'dst_bytes', 'confidence_score']])
```

### 3. API Usage

```python
import requests
import json

# Single prediction
data = {
    "duration": 50,
    "protocol_type": "tcp",
    "src_bytes": 0,
    "dst_bytes": 0,
    "count": 5000,
    "srv_count": 5000
}

response = requests.post('http://localhost:8000/predict', json=data)
result = response.json()

print(f"Is anomaly: {result['is_anomaly']}")
print(f"Confidence: {result['confidence_score']:.2f}")
print(f"Algorithm votes: {result['algorithm_votes']}")
```

### 4. Batch Processing

```python
from pathlib import Path
from src.anomaly_detector import AnomalyDetectionPipeline

pipeline = AnomalyDetectionPipeline(Path('config/config.yaml'))

# Process multiple files
data_dir = Path('data/')
for csv_file in data_dir.glob('*.csv'):
    print(f"\nProcessing {csv_file.name}...")
    results = pipeline.run_pipeline(csv_file)
    
    anomaly_count = results['ensemble_anomaly'].sum()
    anomaly_rate = results['ensemble_anomaly'].mean()
    
    print(f"  Anomalies: {anomaly_count} ({anomaly_rate:.1%})")
    print(f"  High confidence: {(results['anomaly_votes'] >= 3).sum()}")
```

### 5. Generate Synthetic Test Data

```python
from src.data_generator import SyntheticDataGenerator

generator = SyntheticDataGenerator(random_state=42)

# Generate dataset with known anomalies
df, ground_truth = generator.generate_complete_dataset(
    n_normal=1000,
    n_dos=50,
    n_port_scan=30,
    n_exfiltration=20
)

print(f"Generated {len(df)} records")
print(f"Anomalies: {ground_truth.sum()} ({ground_truth.mean():.1%})")

# Save for testing
df.to_csv('test_data/synthetic_data.csv', index=False)
```

### 6. Monitoring and Drift Detection

```python
from pathlib import Path
from src.monitoring import DriftDetector, PerformanceMonitor
import pandas as pd

# Load reference and current data
reference_data = pd.read_csv('anomaly/dataset.csv')
current_data = pd.read_csv('new_data.csv')

# Detect drift
detector = DriftDetector(reference_data, threshold=0.05)
drift_results = detector.detect_drift(current_data)

print(f"Drift detected: {drift_results['drift_detected']}")
for feature, result in drift_results['features'].items():
    if result['drift_detected']:
        print(f"  {feature}: p-value={result['p_value']:.4f}")

# Monitor performance
monitor = PerformanceMonitor(Path('monitoring/logs'))
monitor.log_metrics({
    'anomaly_rate': 0.12,
    'ensemble_anomalies': 98,
    'high_confidence': 45
})

# Check trends
trends = monitor.get_metric_trends('anomaly_rate', window=10)
print(f"Anomaly rate trend: {trends['trend']}")
```

### 7. Hyperparameter Optimization

```python
from src.anomaly_detector import AnomalyDetectionPipeline
import pandas as pd

pipeline = AnomalyDetectionPipeline(Path('config/config.yaml'))
data = pd.read_csv('anomaly/dataset.csv')
scaled_data, _ = pipeline.preprocess_data(data)

# Optimize K-Means
best_k, kmeans_results = pipeline.optimize_kmeans(scaled_data)
print(f"Optimal K-Means clusters: {best_k}")

results_df = pd.DataFrame(kmeans_results)
print(results_df)

# Optimize DBSCAN
best_eps, best_min_samples, dbscan_results = pipeline.optimize_dbscan(scaled_data)
print(f"Optimal DBSCAN: eps={best_eps}, min_samples={best_min_samples}")

results_df = pd.DataFrame(dbscan_results)
print(results_df)
```

### 8. Feature Engineering Analysis

```python
from src.anomaly_detector import AnomalyDetectionPipeline
import pandas as pd

pipeline = AnomalyDetectionPipeline(Path('config/config.yaml'))
data = pd.read_csv('anomaly/dataset.csv')

# Original features
print("Original features:", data.columns.tolist())

# Engineer features
engineered_data = pipeline.engineer_features(data)
print("Engineered features:", engineered_data.columns.tolist())

# New features created
new_features = set(engineered_data.columns) - set(data.columns)
print(f"\nCreated {len(new_features)} new features:")
for feature in new_features:
    print(f"  - {feature}")
```

### 9. Explain Specific Anomaly

```python
from src.anomaly_detector import AnomalyDetectionPipeline
import pandas as pd

pipeline = AnomalyDetectionPipeline(Path('config/config.yaml'))
results = pipeline.run_pipeline(Path('anomaly/dataset.csv'))

# Get high-confidence anomalies
high_conf = results[results['anomaly_votes'] >= 3]

# Load explanations
explanations = pd.read_csv(pipeline.output_dir / 'anomaly_explanations.csv')

# Examine first anomaly
if len(high_conf) > 0:
    idx = high_conf.index[0]
    print(f"Anomaly at index {idx}:")
    print(f"  Votes: {high_conf.loc[idx, 'anomaly_votes']}/4")
    print(f"  Confidence: {high_conf.loc[idx, 'confidence_score']:.2f}")
    
    # Get explanation
    exp = explanations[explanations['index'] == idx].iloc[0]
    print("\n  Feature deviations (z-scores):")
    for col in exp.index:
        if col.endswith('_zscore'):
            feature = col.replace('_zscore', '')
            z_score = exp[col]
            if abs(z_score) > 2:
                print(f"    {feature}: {z_score:.2f} ({'HIGH' if z_score > 0 else 'LOW'})")
```

### 10. Compare Algorithm Performance

```python
from src.anomaly_detector import AnomalyDetectionPipeline
import pandas as pd

pipeline = AnomalyDetectionPipeline(Path('config/config.yaml'))
results = pipeline.run_pipeline(Path('anomaly/dataset.csv'))

# Count detections per algorithm
algorithms = ['kmeans', 'dbscan', 'iso_forest', 'lof']
detection_counts = {}

for algo in algorithms:
    col = f'{algo}_anomaly'
    detection_counts[algo] = results[col].sum()

# Display comparison
print("Algorithm Performance:")
print("-" * 40)
for algo, count in detection_counts.items():
    percentage = (count / len(results)) * 100
    print(f"{algo:15s}: {count:3d} anomalies ({percentage:5.1f}%)")

print("-" * 40)
print(f"{'Ensemble':15s}: {results['ensemble_anomaly'].sum():3d} anomalies ({results['ensemble_anomaly'].mean()*100:5.1f}%)")

# Agreement matrix
print("\nAlgorithm Agreement:")
for i, algo1 in enumerate(algorithms):
    for algo2 in algorithms[i+1:]:
        col1 = f'{algo1}_anomaly'
        col2 = f'{algo2}_anomaly'
        agreement = (results[col1] == results[col2]).mean()
        print(f"  {algo1} vs {algo2}: {agreement:.1%}")
```

## Common Patterns

### Pattern 1: DoS Attack Detection
```python
# Characteristics: High count, low bytes, long duration
dos_pattern = results[
    (results['count'] > 1000) & 
    (results['src_bytes'] < 100) & 
    (results['duration'] > 10)
]
print(f"Potential DoS attacks: {len(dos_pattern)}")
```

### Pattern 2: Port Scan Detection
```python
# Characteristics: Many connections, zero bytes
port_scan = results[
    (results['count'] > 100) & 
    (results['src_bytes'] == 0) & 
    (results['dst_bytes'] == 0)
]
print(f"Potential port scans: {len(port_scan)}")
```

### Pattern 3: Data Exfiltration
```python
# Characteristics: Very high source bytes, low destination bytes
exfiltration = results[
    (results['src_bytes'] > 10000) & 
    (results['dst_bytes'] < 5000)
]
print(f"Potential data exfiltration: {len(exfiltration)}")
```

## Visualization Examples

### Custom Visualization
```python
import matplotlib.pyplot as plt
import seaborn as sns

# Load results
results = pd.read_csv('outputs/latest/final_results.csv')

# Create custom plot
fig, axes = plt.subplots(1, 2, figsize=(14, 6))

# Plot 1: Anomaly distribution by protocol
protocol_map = {0: 'tcp', 1: 'udp', 2: 'icmp'}
results['protocol_name'] = results['protocol_type'].map(protocol_map)

anomaly_by_protocol = results.groupby('protocol_name')['ensemble_anomaly'].mean()
anomaly_by_protocol.plot(kind='bar', ax=axes[0], color='coral')
axes[0].set_title('Anomaly Rate by Protocol')
axes[0].set_ylabel('Anomaly Rate')

# Plot 2: Confidence score distribution
axes[1].hist(results['confidence_score'], bins=20, edgecolor='black', color='skyblue')
axes[1].set_title('Confidence Score Distribution')
axes[1].set_xlabel('Confidence Score')
axes[1].set_ylabel('Frequency')

plt.tight_layout()
plt.savefig('custom_analysis.png', dpi=300)
plt.show()
```

## Integration Examples

### Send Alerts via Email
```python
import smtplib
from email.mime.text import MIMEText

def send_alert(anomaly_data):
    msg = MIMEText(f"Detected {len(anomaly_data)} high-confidence anomalies")
    msg['Subject'] = '⚠️ Network Anomaly Alert'
    msg['From'] = 'alerts@example.com'
    msg['To'] = 'security@example.com'
    
    with smtplib.SMTP('localhost') as server:
        server.send_message(msg)

# Use after detection
high_conf_anomalies = results[results['anomaly_votes'] >= 3]
if len(high_conf_anomalies) > 0:
    send_alert(high_conf_anomalies)
```

### Log to Database
```python
import sqlite3

def log_to_database(results):
    conn = sqlite3.connect('anomalies.db')
    results.to_sql('detections', conn, if_exists='append', index=False)
    conn.close()

# Use after detection
log_to_database(results)
```

### Webhook Integration
```python
import requests

def send_webhook(anomaly_count):
    webhook_url = 'https://hooks.slack.com/services/YOUR/WEBHOOK/URL'
    payload = {
        'text': f'🚨 Detected {anomaly_count} network anomalies'
    }
    requests.post(webhook_url, json=payload)

# Use after detection
if results['ensemble_anomaly'].sum() > 10:
    send_webhook(results['ensemble_anomaly'].sum())
```

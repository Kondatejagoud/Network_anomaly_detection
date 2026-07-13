"""
Model Monitoring and Data Drift Detection
Tracks performance metrics and detects distribution shifts
"""

import numpy as np
import pandas as pd
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple
from scipy import stats
import json
import logging

class DriftDetector:
    """Detect data drift using statistical tests"""
    
    def __init__(self, reference_data: pd.DataFrame, threshold: float = 0.05):
        self.reference_data = reference_data
        self.threshold = threshold
        self.logger = logging.getLogger(__name__)
    
    def ks_test(self, current_data: pd.DataFrame, feature: str) -> Tuple[float, bool]:
        """Kolmogorov-Smirnov test for distribution drift"""
        if feature not in self.reference_data.columns or feature not in current_data.columns:
            return 1.0, False
        
        statistic, p_value = stats.ks_2samp(
            self.reference_data[feature].dropna(),
            current_data[feature].dropna()
        )
        
        drift_detected = p_value < self.threshold
        return p_value, drift_detected
    
    def chi_square_test(self, current_data: pd.DataFrame, feature: str) -> Tuple[float, bool]:
        """Chi-square test for categorical feature drift"""
        if feature not in self.reference_data.columns or feature not in current_data.columns:
            return 1.0, False
        
        ref_counts = self.reference_data[feature].value_counts()
        curr_counts = current_data[feature].value_counts()
        
        # Align categories
        all_categories = set(ref_counts.index) | set(curr_counts.index)
        ref_freq = [ref_counts.get(cat, 0) for cat in all_categories]
        curr_freq = [curr_counts.get(cat, 0) for cat in all_categories]
        
        if sum(curr_freq) == 0:
            return 1.0, False
        
        statistic, p_value = stats.chisquare(curr_freq, ref_freq)
        drift_detected = p_value < self.threshold
        
        return p_value, drift_detected
    
    def detect_drift(self, current_data: pd.DataFrame) -> Dict:
        """Detect drift across all features"""
        results = {
            'timestamp': datetime.now().isoformat(),
            'features': {},
            'drift_detected': False
        }
        
        numeric_features = self.reference_data.select_dtypes(include=[np.number]).columns
        categorical_features = self.reference_data.select_dtypes(exclude=[np.number]).columns
        
        # Test numeric features
        for feature in numeric_features:
            p_value, drift = self.ks_test(current_data, feature)
            results['features'][feature] = {
                'test': 'ks_test',
                'p_value': float(p_value),
                'drift_detected': bool(drift)
            }
            if drift:
                results['drift_detected'] = True
        
        # Test categorical features
        for feature in categorical_features:
            p_value, drift = self.chi_square_test(current_data, feature)
            results['features'][feature] = {
                'test': 'chi_square',
                'p_value': float(p_value),
                'drift_detected': bool(drift)
            }
            if drift:
                results['drift_detected'] = True
        
        return results


class PerformanceMonitor:
    """Monitor model performance over time"""
    
    def __init__(self, log_dir: Path):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.metrics_file = self.log_dir / 'performance_metrics.jsonl'
        self.logger = logging.getLogger(__name__)
    
    def log_metrics(self, metrics: Dict):
        """Log performance metrics"""
        metrics['timestamp'] = datetime.now().isoformat()
        
        with open(self.metrics_file, 'a') as f:
            f.write(json.dumps(metrics) + '\n')
        
        self.logger.info(f"Logged metrics: {metrics}")
    
    def load_metrics(self) -> List[Dict]:
        """Load historical metrics"""
        if not self.metrics_file.exists():
            return []
        
        metrics = []
        with open(self.metrics_file, 'r') as f:
            for line in f:
                metrics.append(json.loads(line))
        
        return metrics
    
    def get_metric_trends(self, metric_name: str, window: int = 10) -> Dict:
        """Analyze metric trends"""
        metrics = self.load_metrics()
        
        if len(metrics) == 0:
            return {'trend': 'unknown', 'values': []}
        
        values = [m.get(metric_name, 0) for m in metrics[-window:]]
        
        if len(values) < 2:
            return {'trend': 'insufficient_data', 'values': values}
        
        # Simple trend detection
        recent_avg = np.mean(values[-3:]) if len(values) >= 3 else values[-1]
        historical_avg = np.mean(values[:-3]) if len(values) > 3 else values[0]
        
        if recent_avg > historical_avg * 1.1:
            trend = 'increasing'
        elif recent_avg < historical_avg * 0.9:
            trend = 'decreasing'
        else:
            trend = 'stable'
        
        return {
            'trend': trend,
            'values': values,
            'recent_avg': float(recent_avg),
            'historical_avg': float(historical_avg)
        }
    
    def check_performance_degradation(self, threshold: float = 0.2) -> bool:
        """Check if performance has degraded significantly"""
        metrics = self.load_metrics()
        
        if len(metrics) < 5:
            return False
        
        # Check anomaly rate trend
        anomaly_rates = [m.get('anomaly_rate', 0) for m in metrics]
        recent_rate = np.mean(anomaly_rates[-3:])
        baseline_rate = np.mean(anomaly_rates[:5])
        
        # Significant increase in anomaly rate might indicate issues
        if recent_rate > baseline_rate * (1 + threshold):
            self.logger.warning(f"Performance degradation detected: anomaly rate increased from {baseline_rate:.3f} to {recent_rate:.3f}")
            return True
        
        return False


class ModelVersionManager:
    """Manage model versions and trigger retraining"""
    
    def __init__(self, models_dir: Path):
        self.models_dir = Path(models_dir)
        self.models_dir.mkdir(parents=True, exist_ok=True)
        self.version_file = self.models_dir / 'versions.json'
        self.logger = logging.getLogger(__name__)
    
    def save_version(self, version_info: Dict):
        """Save model version information"""
        versions = self.load_versions()
        versions.append(version_info)
        
        with open(self.version_file, 'w') as f:
            json.dump(versions, f, indent=2)
        
        self.logger.info(f"Saved model version: {version_info['version']}")
    
    def load_versions(self) -> List[Dict]:
        """Load version history"""
        if not self.version_file.exists():
            return []
        
        with open(self.version_file, 'r') as f:
            return json.load(f)
    
    def get_latest_version(self) -> Dict:
        """Get latest model version"""
        versions = self.load_versions()
        return versions[-1] if versions else {}
    
    def should_retrain(self, drift_detected: bool, performance_degraded: bool) -> bool:
        """Determine if model should be retrained"""
        if drift_detected:
            self.logger.warning("Data drift detected - retraining recommended")
            return True
        
        if performance_degraded:
            self.logger.warning("Performance degradation detected - retraining recommended")
            return True
        
        return False


def main():
    """Example monitoring workflow"""
    # Setup
    log_dir = Path('monitoring/logs')
    log_dir.mkdir(parents=True, exist_ok=True)
    
    # Initialize monitors
    monitor = PerformanceMonitor(log_dir)
    version_manager = ModelVersionManager(Path('monitoring/models'))
    
    # Log sample metrics
    sample_metrics = {
        'anomaly_rate': 0.12,
        'ensemble_anomalies': 98,
        'high_confidence': 45,
        'total_records': 820
    }
    
    monitor.log_metrics(sample_metrics)
    
    # Check trends
    trends = monitor.get_metric_trends('anomaly_rate')
    print(f"Anomaly rate trend: {trends}")
    
    # Check for degradation
    degraded = monitor.check_performance_degradation()
    print(f"Performance degraded: {degraded}")
    
    # Save version
    version_info = {
        'version': '1.0.0',
        'timestamp': datetime.now().isoformat(),
        'metrics': sample_metrics
    }
    version_manager.save_version(version_info)
    
    print("Monitoring setup complete")


if __name__ == '__main__':
    main()

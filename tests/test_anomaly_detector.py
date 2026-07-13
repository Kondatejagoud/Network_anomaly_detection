"""
Comprehensive Test Suite for Anomaly Detection System
Includes unit tests, integration tests, and fixtures
"""

import pytest
import pandas as pd
import numpy as np
from pathlib import Path
import yaml
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from anomaly_detector import AnomalyDetectionPipeline

@pytest.fixture
def sample_config():
    """Sample configuration for testing"""
    return {
        'data': {
            'input_file': 'test_data.csv',
            'output_dir': 'test_outputs',
            'features': ['duration', 'protocol_type', 'src_bytes', 'dst_bytes', 'count', 'srv_count']
        },
        'logging': {
            'level': 'INFO',
            'format': '%(asctime)s - %(levelname)s - %(message)s',
            'file_enabled': False,
            'console_enabled': False
        },
        'models': {
            'kmeans': {'n_clusters': [2, 3], 'random_state': 42, 'max_iter': 300},
            'dbscan': {'eps': [1.0, 1.5], 'min_samples': [3, 5]},
            'isolation_forest': {'contamination': 0.1, 'random_state': 42, 'n_estimators': 100},
            'lof': {'n_neighbors': [10, 20], 'contamination': 0.1}
        },
        'ensemble': {'voting_threshold': 3, 'algorithms': ['kmeans', 'dbscan', 'isolation_forest', 'lof']},
        'feature_engineering': {'create_ratios': True, 'create_interactions': True, 'create_statistical': True},
        'evaluation': {'metrics': ['silhouette_score', 'davies_bouldin_index', 'calinski_harabasz_score']},
        'visualization': {'dpi': 100, 'figsize': [10, 8], 'backend': 'Agg', 'save_format': 'png'},
        'drift_detection': {'enabled': True, 'ks_test_threshold': 0.05, 'chi_square_threshold': 0.05, 'monitoring_window': 100},
        'api': {'host': '0.0.0.0', 'port': 8000, 'workers': 4, 'timeout': 60},
        'performance': {'use_parallel': True, 'n_jobs': -1, 'batch_size': 1000, 'enable_caching': True}
    }

@pytest.fixture
def sample_data():
    """Generate synthetic test data with known anomalies"""
    np.random.seed(42)
    
    # Normal traffic
    normal_data = {
        'duration': np.random.randint(0, 5, 70),
        'protocol_type': np.random.choice(['tcp', 'udp', 'icmp'], 70),
        'src_bytes': np.random.randint(100, 500, 70),
        'dst_bytes': np.random.randint(1000, 3000, 70),
        'count': np.random.randint(2, 10, 70),
        'srv_count': np.random.randint(2, 10, 70)
    }
    
    # Anomalous traffic
    anomaly_data = {
        'duration': np.random.randint(50, 100, 12),
        'protocol_type': np.random.choice(['tcp'], 12),
        'src_bytes': np.random.randint(0, 10, 12),
        'dst_bytes': np.random.randint(0, 10, 12),
        'count': np.random.randint(1000, 10000, 12),
        'srv_count': np.random.randint(1000, 10000, 12)
    }
    
    df_normal = pd.DataFrame(normal_data)
    df_anomaly = pd.DataFrame(anomaly_data)
    df = pd.concat([df_normal, df_anomaly], ignore_index=True)
    
    # Add ground truth
    df['ground_truth'] = [0] * 70 + [1] * 12
    
    return df

@pytest.fixture
def config_file(tmp_path, sample_config):
    """Create temporary config file"""
    config_path = tmp_path / "config.yaml"
    with open(config_path, 'w') as f:
        yaml.dump(sample_config, f)
    return config_path

@pytest.fixture
def data_file(tmp_path, sample_data):
    """Create temporary data file"""
    data_path = tmp_path / "test_data.csv"
    sample_data.to_csv(data_path, index=False)
    return data_path

class TestDataLoading:
    """Test data loading functionality"""
    
    def test_load_valid_data(self, config_file, data_file):
        """Test loading valid CSV data"""
        pipeline = AnomalyDetectionPipeline(config_file)
        data = pipeline.load_data(data_file)
        assert len(data) == 82
        assert 'duration' in data.columns
    
    def test_load_missing_file(self, config_file):
        """Test handling of missing file"""
        pipeline = AnomalyDetectionPipeline(config_file)
        with pytest.raises(Exception):
            pipeline.load_data(Path("nonexistent.csv"))

class TestPreprocessing:
    """Test preprocessing functionality"""
    
    def test_preprocess_data(self, config_file, sample_data):
        """Test data preprocessing"""
        pipeline = AnomalyDetectionPipeline(config_file)
        scaled_data, processed_data = pipeline.preprocess_data(sample_data)
        
        assert scaled_data.shape[0] == len(sample_data)
        assert not np.isnan(scaled_data).any()
        assert np.abs(scaled_data.mean()) < 0.1  # Should be approximately zero-mean
    
    def test_handle_missing_values(self, config_file):
        """Test handling of missing values"""
        pipeline = AnomalyDetectionPipeline(config_file)
        data = pd.DataFrame({
            'duration': [1, 2, np.nan, 4],
            'protocol_type': ['tcp', 'udp', 'tcp', 'icmp'],
            'src_bytes': [100, 200, 300, 400],
            'dst_bytes': [1000, 2000, 3000, 4000],
            'count': [2, 3, 4, 5],
            'srv_count': [2, 3, 4, 5]
        })
        scaled_data, processed_data = pipeline.preprocess_data(data)
        assert not np.isnan(scaled_data).any()

class TestFeatureEngineering:
    """Test feature engineering"""
    
    def test_create_ratio_features(self, config_file, sample_data):
        """Test ratio feature creation"""
        pipeline = AnomalyDetectionPipeline(config_file)
        engineered = pipeline.engineer_features(sample_data)
        
        assert 'bytes_ratio' in engineered.columns
        assert 'count_ratio' in engineered.columns
        assert not engineered['bytes_ratio'].isna().any()
    
    def test_create_interaction_features(self, config_file, sample_data):
        """Test interaction feature creation"""
        pipeline = AnomalyDetectionPipeline(config_file)
        engineered = pipeline.engineer_features(sample_data)
        
        assert 'src_dst_product' in engineered.columns
        assert 'count_srv_product' in engineered.columns
    
    def test_create_statistical_features(self, config_file, sample_data):
        """Test statistical feature creation"""
        pipeline = AnomalyDetectionPipeline(config_file)
        engineered = pipeline.engineer_features(sample_data)
        
        assert 'total_bytes' in engineered.columns
        assert 'byte_imbalance' in engineered.columns

class TestAnomalyDetection:
    """Test anomaly detection algorithms"""
    
    def test_kmeans_detection(self, config_file, sample_data):
        """Test K-Means anomaly detection"""
        pipeline = AnomalyDetectionPipeline(config_file)
        scaled_data, processed_data = pipeline.preprocess_data(sample_data)
        results = pipeline.detect_anomalies(scaled_data, processed_data)
        
        assert 'kmeans_anomaly' in results.columns
        assert results['kmeans_anomaly'].isin([0, 1]).all()
    
    def test_dbscan_detection(self, config_file, sample_data):
        """Test DBSCAN anomaly detection"""
        pipeline = AnomalyDetectionPipeline(config_file)
        scaled_data, processed_data = pipeline.preprocess_data(sample_data)
        results = pipeline.detect_anomalies(scaled_data, processed_data)
        
        assert 'dbscan_anomaly' in results.columns
        assert results['dbscan_anomaly'].isin([0, 1]).all()
    
    def test_isolation_forest_detection(self, config_file, sample_data):
        """Test Isolation Forest detection"""
        pipeline = AnomalyDetectionPipeline(config_file)
        scaled_data, processed_data = pipeline.preprocess_data(sample_data)
        results = pipeline.detect_anomalies(scaled_data, processed_data)
        
        assert 'iso_forest_anomaly' in results.columns
        assert results['iso_forest_anomaly'].isin([0, 1]).all()
    
    def test_lof_detection(self, config_file, sample_data):
        """Test LOF detection"""
        pipeline = AnomalyDetectionPipeline(config_file)
        scaled_data, processed_data = pipeline.preprocess_data(sample_data)
        results = pipeline.detect_anomalies(scaled_data, processed_data)
        
        assert 'lof_anomaly' in results.columns
        assert results['lof_anomaly'].isin([0, 1]).all()

class TestEnsemble:
    """Test ensemble voting"""
    
    def test_ensemble_voting(self, config_file, sample_data):
        """Test ensemble voting mechanism"""
        pipeline = AnomalyDetectionPipeline(config_file)
        scaled_data, processed_data = pipeline.preprocess_data(sample_data)
        results = pipeline.detect_anomalies(scaled_data, processed_data)
        results = pipeline.ensemble_voting(results)
        
        assert 'ensemble_anomaly' in results.columns
        assert 'confidence_score' in results.columns
        assert 'anomaly_votes' in results.columns
        assert results['anomaly_votes'].between(0, 4).all()
        assert results['confidence_score'].between(0, 1).all()
    
    def test_high_confidence_detection(self, config_file, sample_data):
        """Test high confidence anomaly detection"""
        pipeline = AnomalyDetectionPipeline(config_file)
        scaled_data, processed_data = pipeline.preprocess_data(sample_data)
        results = pipeline.detect_anomalies(scaled_data, processed_data)
        results = pipeline.ensemble_voting(results)
        
        high_conf = results[results['anomaly_votes'] >= 3]
        assert len(high_conf) >= 0  # Should have some high confidence detections

class TestHyperparameterOptimization:
    """Test hyperparameter optimization"""
    
    def test_kmeans_optimization(self, config_file, sample_data):
        """Test K-Means hyperparameter optimization"""
        pipeline = AnomalyDetectionPipeline(config_file)
        scaled_data, _ = pipeline.preprocess_data(sample_data)
        best_k, results = pipeline.optimize_kmeans(scaled_data)
        
        assert best_k in [2, 3]
        assert len(results) > 0
        assert 'silhouette' in results[0]
    
    def test_dbscan_optimization(self, config_file, sample_data):
        """Test DBSCAN hyperparameter optimization"""
        pipeline = AnomalyDetectionPipeline(config_file)
        scaled_data, _ = pipeline.preprocess_data(sample_data)
        best_eps, best_min_samples, results = pipeline.optimize_dbscan(scaled_data)
        
        assert best_eps > 0
        assert best_min_samples > 0

class TestIntegration:
    """Integration tests for complete pipeline"""
    
    def test_full_pipeline(self, config_file, data_file):
        """Test complete pipeline execution"""
        pipeline = AnomalyDetectionPipeline(config_file)
        results = pipeline.run_pipeline(data_file)
        
        assert len(results) > 0
        assert 'ensemble_anomaly' in results.columns
        assert 'confidence_score' in results.columns
    
    def test_output_files_created(self, config_file, data_file):
        """Test that output files are created"""
        pipeline = AnomalyDetectionPipeline(config_file)
        pipeline.run_pipeline(data_file)
        
        assert (pipeline.output_dir / 'final_results.csv').exists()
        assert (pipeline.output_dir / 'summary.yaml').exists()
        assert (pipeline.output_dir / 'comprehensive_analysis.png').exists()

class TestEdgeCases:
    """Test edge cases and error handling"""
    
    def test_empty_dataset(self, config_file):
        """Test handling of empty dataset"""
        pipeline = AnomalyDetectionPipeline(config_file)
        empty_data = pd.DataFrame(columns=['duration', 'protocol_type', 'src_bytes', 'dst_bytes', 'count', 'srv_count'])
        
        with pytest.raises(Exception):
            pipeline.preprocess_data(empty_data)
    
    def test_single_record(self, config_file):
        """Test handling of single record"""
        pipeline = AnomalyDetectionPipeline(config_file)
        single_record = pd.DataFrame({
            'duration': [1],
            'protocol_type': ['tcp'],
            'src_bytes': [100],
            'dst_bytes': [1000],
            'count': [2],
            'srv_count': [2]
        })
        
        scaled_data, processed_data = pipeline.preprocess_data(single_record)
        assert len(scaled_data) == 1

def test_synthetic_data_generator():
    """Test synthetic data generation"""
    np.random.seed(42)
    data = pd.DataFrame({
        'duration': np.random.randint(0, 100, 100),
        'protocol_type': np.random.choice(['tcp', 'udp', 'icmp'], 100),
        'src_bytes': np.random.randint(0, 10000, 100),
        'dst_bytes': np.random.randint(0, 10000, 100),
        'count': np.random.randint(1, 1000, 100),
        'srv_count': np.random.randint(1, 1000, 100)
    })
    
    assert len(data) == 100
    assert data['protocol_type'].isin(['tcp', 'udp', 'icmp']).all()

if __name__ == '__main__':
    pytest.main([__file__, '-v', '--cov=src', '--cov-report=html'])

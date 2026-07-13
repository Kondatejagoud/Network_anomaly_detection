"""
Production-Ready Network Traffic Anomaly Detection System
Includes logging, error handling, evaluation metrics, and modular design
"""

import os
import logging
import warnings
from pathlib import Path
from datetime import datetime
from typing import Dict, Tuple, List, Any
import yaml
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.cluster import KMeans, DBSCAN
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor, NearestNeighbors
from sklearn.metrics import silhouette_score, davies_bouldin_score, calinski_harabasz_score
from sklearn.feature_selection import mutual_info_regression
import joblib

warnings.filterwarnings('ignore')

class AnomalyDetectionPipeline:
    """Complete anomaly detection pipeline with ensemble methods"""
    
    def __init__(self, config_path: Path):
        """Initialize pipeline with configuration"""
        self.config = self._load_config(config_path)
        self.logger = self._setup_logging()
        self.timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.output_dir = Path(self.config['data']['output_dir']) / self.timestamp
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.scaler = StandardScaler()
        self.label_encoder = LabelEncoder()
        self.pca = PCA(n_components=2)
        
    def _load_config(self, config_path: Path) -> Dict:
        """Load YAML configuration"""
        try:
            with open(config_path, 'r') as f:
                return yaml.safe_load(f)
        except Exception as e:
            raise RuntimeError(f"Failed to load config: {e}")
    
    def _setup_logging(self) -> logging.Logger:
        """Setup comprehensive logging"""
        logger = logging.getLogger('AnomalyDetection')
        logger.setLevel(self.config['logging']['level'])
        formatter = logging.Formatter(self.config['logging']['format'])
        
        if self.config['logging']['console_enabled']:
            ch = logging.StreamHandler()
            ch.setFormatter(formatter)
            logger.addHandler(ch)
        
        if self.config['logging']['file_enabled']:
            log_dir = Path('logs')
            log_dir.mkdir(exist_ok=True)
            fh = logging.FileHandler(log_dir / f'anomaly_detection_{datetime.now().strftime("%Y%m%d")}.log')
            fh.setFormatter(formatter)
            logger.addHandler(fh)
        
        return logger
    
    def load_data(self, file_path: Path) -> pd.DataFrame:
        """Load and validate dataset"""
        try:
            self.logger.info(f"Loading data from {file_path}")
            data = pd.read_csv(file_path)
            self.logger.info(f"Loaded {len(data)} records with {len(data.columns)} features")
            return data
        except Exception as e:
            self.logger.error(f"Failed to load data: {e}")
            raise
    
    def preprocess_data(self, data: pd.DataFrame) -> Tuple[np.ndarray, pd.DataFrame]:
        """Preprocess data with encoding and scaling"""
        try:
            self.logger.info("Starting preprocessing")
            df = data.copy()
            
            # Encode categorical
            if 'protocol_type' in df.columns:
                df['protocol_type'] = self.label_encoder.fit_transform(df['protocol_type'])
            
            # Handle missing values
            df.fillna(0, inplace=True)
            
            # Scale features
            scaled_data = self.scaler.fit_transform(df)
            
            self.logger.info("Preprocessing completed")
            return scaled_data, df
        except Exception as e:
            self.logger.error(f"Preprocessing failed: {e}")
            raise
    
    def engineer_features(self, data: pd.DataFrame) -> pd.DataFrame:
        """Create advanced features"""
        try:
            self.logger.info("Engineering features")
            df = data.copy()
            
            if self.config['feature_engineering']['create_ratios']:
                df['bytes_ratio'] = df['src_bytes'] / (df['dst_bytes'] + 1)
                df['count_ratio'] = df['count'] / (df['srv_count'] + 1)
                df['duration_per_count'] = df['duration'] / (df['count'] + 1)
            
            if self.config['feature_engineering']['create_interactions']:
                df['src_dst_product'] = df['src_bytes'] * df['dst_bytes']
                df['count_srv_product'] = df['count'] * df['srv_count']
            
            if self.config['feature_engineering']['create_statistical']:
                df['total_bytes'] = df['src_bytes'] + df['dst_bytes']
                df['byte_imbalance'] = abs(df['src_bytes'] - df['dst_bytes'])
            
            self.logger.info(f"Created {len(df.columns) - len(data.columns)} new features")
            return df
        except Exception as e:
            self.logger.error(f"Feature engineering failed: {e}")
            raise
    
    def optimize_kmeans(self, scaled_data: np.ndarray) -> Tuple[int, Dict]:
        """Find optimal K-Means clusters"""
        self.logger.info("Optimizing K-Means hyperparameters")
        results = []
        
        for n_clusters in self.config['models']['kmeans']['n_clusters']:
            try:
                kmeans = KMeans(n_clusters=n_clusters, random_state=self.config['models']['kmeans']['random_state'])
                labels = kmeans.fit_predict(scaled_data)
                
                if len(np.unique(labels)) > 1:
                    sil = silhouette_score(scaled_data, labels)
                    dbi = davies_bouldin_score(scaled_data, labels)
                    chi = calinski_harabasz_score(scaled_data, labels)
                    results.append({'n_clusters': n_clusters, 'silhouette': sil, 'davies_bouldin': dbi, 'calinski_harabasz': chi})
            except Exception as e:
                self.logger.warning(f"K-Means with {n_clusters} clusters failed: {e}")
        
        df_results = pd.DataFrame(results)
        df_results.to_csv(self.output_dir / 'kmeans_optimization.csv', index=False)
        best_idx = df_results['silhouette'].idxmax()
        best_n = df_results.loc[best_idx, 'n_clusters']
        self.logger.info(f"Optimal K-Means clusters: {best_n}")
        return int(best_n), df_results.to_dict('records')
    
    def optimize_dbscan(self, scaled_data: np.ndarray) -> Tuple[float, int, Dict]:
        """Find optimal DBSCAN parameters using k-distance graph"""
        self.logger.info("Optimizing DBSCAN hyperparameters")
        
        # K-distance graph for eps estimation
        k = 5
        nbrs = NearestNeighbors(n_neighbors=k).fit(scaled_data)
        distances, _ = nbrs.kneighbors(scaled_data)
        distances = np.sort(distances[:, k-1], axis=0)
        
        # Save k-distance plot
        plt.figure(figsize=(10, 6))
        plt.plot(distances)
        plt.ylabel('k-distance')
        plt.xlabel('Data Points sorted by distance')
        plt.title('K-distance Graph for DBSCAN eps Selection')
        plt.grid(True)
        plt.savefig(self.output_dir / 'kdistance_graph.png', dpi=self.config['visualization']['dpi'])
        plt.close()
        
        results = []
        for eps in self.config['models']['dbscan']['eps']:
            for min_samples in self.config['models']['dbscan']['min_samples']:
                try:
                    dbscan = DBSCAN(eps=eps, min_samples=min_samples)
                    labels = dbscan.fit_predict(scaled_data)
                    n_clusters = len(set(labels)) - (1 if -1 in labels else 0)
                    n_noise = list(labels).count(-1)
                    
                    if n_clusters > 0 and n_noise < len(labels):
                        valid_labels = labels[labels != -1]
                        valid_data = scaled_data[labels != -1]
                        if len(np.unique(valid_labels)) > 1:
                            sil = silhouette_score(valid_data, valid_labels)
                            results.append({'eps': eps, 'min_samples': min_samples, 'n_clusters': n_clusters, 
                                          'n_noise': n_noise, 'silhouette': sil})
                except Exception as e:
                    self.logger.warning(f"DBSCAN with eps={eps}, min_samples={min_samples} failed: {e}")
        
        df_results = pd.DataFrame(results)
        df_results.to_csv(self.output_dir / 'dbscan_optimization.csv', index=False)
        
        if len(df_results) > 0:
            best_idx = df_results['silhouette'].idxmax()
            best_eps = df_results.loc[best_idx, 'eps']
            best_min_samples = df_results.loc[best_idx, 'min_samples']
            self.logger.info(f"Optimal DBSCAN: eps={best_eps}, min_samples={best_min_samples}")
            return best_eps, int(best_min_samples), df_results.to_dict('records')
        else:
            return 1.5, 5, []
    
    def detect_anomalies(self, scaled_data: np.ndarray, data: pd.DataFrame) -> pd.DataFrame:
        """Run all anomaly detection algorithms"""
        self.logger.info("Running anomaly detection algorithms")
        df = data.copy()
        
        # K-Means
        try:
            best_k, _ = self.optimize_kmeans(scaled_data)
            kmeans = KMeans(n_clusters=best_k, random_state=self.config['models']['kmeans']['random_state'])
            df['kmeans_cluster'] = kmeans.fit_predict(scaled_data)
            anomaly_cluster = df['kmeans_cluster'].value_counts().idxmin()
            df['kmeans_anomaly'] = (df['kmeans_cluster'] == anomaly_cluster).astype(int)
            self.logger.info(f"K-Means detected {df['kmeans_anomaly'].sum()} anomalies")
        except Exception as e:
            self.logger.error(f"K-Means failed: {e}")
            df['kmeans_anomaly'] = 0
        
        # DBSCAN
        try:
            best_eps, best_min_samples, _ = self.optimize_dbscan(scaled_data)
            dbscan = DBSCAN(eps=best_eps, min_samples=best_min_samples)
            df['dbscan_cluster'] = dbscan.fit_predict(scaled_data)
            df['dbscan_anomaly'] = (df['dbscan_cluster'] == -1).astype(int)
            self.logger.info(f"DBSCAN detected {df['dbscan_anomaly'].sum()} anomalies")
        except Exception as e:
            self.logger.error(f"DBSCAN failed: {e}")
            df['dbscan_anomaly'] = 0
        
        # Isolation Forest
        try:
            iso_forest = IsolationForest(
                contamination=self.config['models']['isolation_forest']['contamination'],
                random_state=self.config['models']['isolation_forest']['random_state'],
                n_estimators=self.config['models']['isolation_forest']['n_estimators']
            )
            df['iso_forest_pred'] = iso_forest.fit_predict(scaled_data)
            df['iso_forest_anomaly'] = (df['iso_forest_pred'] == -1).astype(int)
            self.logger.info(f"Isolation Forest detected {df['iso_forest_anomaly'].sum()} anomalies")
        except Exception as e:
            self.logger.error(f"Isolation Forest failed: {e}")
            df['iso_forest_anomaly'] = 0
        
        # Local Outlier Factor
        try:
            lof = LocalOutlierFactor(
                n_neighbors=self.config['models']['lof']['n_neighbors'][0],
                contamination=self.config['models']['lof']['contamination']
            )
            df['lof_pred'] = lof.fit_predict(scaled_data)
            df['lof_anomaly'] = (df['lof_pred'] == -1).astype(int)
            self.logger.info(f"LOF detected {df['lof_anomaly'].sum()} anomalies")
        except Exception as e:
            self.logger.error(f"LOF failed: {e}")
            df['lof_anomaly'] = 0
        
        return df
    
    def ensemble_voting(self, data: pd.DataFrame) -> pd.DataFrame:
        """Combine predictions using ensemble voting"""
        self.logger.info("Performing ensemble voting")
        df = data.copy()
        
        anomaly_cols = ['kmeans_anomaly', 'dbscan_anomaly', 'iso_forest_anomaly', 'lof_anomaly']
        df['anomaly_votes'] = df[anomaly_cols].sum(axis=1)
        df['ensemble_anomaly'] = (df['anomaly_votes'] >= self.config['ensemble']['voting_threshold']).astype(int)
        df['confidence_score'] = df['anomaly_votes'] / len(anomaly_cols)
        
        high_conf = (df['anomaly_votes'] >= 3).sum()
        low_conf = ((df['anomaly_votes'] >= 1) & (df['anomaly_votes'] < 3)).sum()
        
        self.logger.info(f"Ensemble: {df['ensemble_anomaly'].sum()} anomalies")
        self.logger.info(f"High confidence: {high_conf}, Uncertain: {low_conf}")
        
        return df
    
    def explain_anomalies(self, data: pd.DataFrame, original_data: pd.DataFrame) -> pd.DataFrame:
        """Generate explanations for detected anomalies"""
        self.logger.info("Generating anomaly explanations")
        
        anomalies = data[data['ensemble_anomaly'] == 1].copy()
        normal = data[data['ensemble_anomaly'] == 0]
        
        feature_cols = self.config['data']['features']
        explanations = []
        
        for idx, row in anomalies.iterrows():
            explanation = {'index': idx}
            for col in feature_cols:
                if col in original_data.columns:
                    val = original_data.loc[idx, col]
                    # Skip categorical features
                    if col == 'protocol_type':
                        explanation[f'{col}_value'] = val
                        continue
                    mean_normal = normal[col].mean() if col in normal.columns else 0
                    std_normal = normal[col].std() if col in normal.columns else 1
                    z_score = (val - mean_normal) / (std_normal + 1e-10)
                    explanation[f'{col}_value'] = val
                    explanation[f'{col}_zscore'] = z_score
            explanations.append(explanation)
        
        df_explanations = pd.DataFrame(explanations)
        df_explanations.to_csv(self.output_dir / 'anomaly_explanations.csv', index=False)
        
        return df_explanations
    
    def visualize_results(self, scaled_data: np.ndarray, data: pd.DataFrame):
        """Create comprehensive visualizations"""
        self.logger.info("Creating visualizations")
        
        # PCA transformation
        pca_result = self.pca.fit_transform(scaled_data)
        data['pca1'] = pca_result[:, 0]
        data['pca2'] = pca_result[:, 1]
        
        fig, axes = plt.subplots(2, 3, figsize=(18, 12))
        
        # K-Means
        axes[0, 0].scatter(data[data['kmeans_anomaly']==0]['pca1'], data[data['kmeans_anomaly']==0]['pca2'], 
                          c='green', alpha=0.6, s=50, label='Normal')
        axes[0, 0].scatter(data[data['kmeans_anomaly']==1]['pca1'], data[data['kmeans_anomaly']==1]['pca2'], 
                          c='red', alpha=0.8, s=100, marker='X', label='Anomaly')
        axes[0, 0].set_title('K-Means Detection')
        axes[0, 0].legend()
        axes[0, 0].grid(True, alpha=0.3)
        
        # DBSCAN
        axes[0, 1].scatter(data[data['dbscan_anomaly']==0]['pca1'], data[data['dbscan_anomaly']==0]['pca2'], 
                          c='blue', alpha=0.6, s=50, label='Normal')
        axes[0, 1].scatter(data[data['dbscan_anomaly']==1]['pca1'], data[data['dbscan_anomaly']==1]['pca2'], 
                          c='orange', alpha=0.8, s=100, marker='X', label='Anomaly')
        axes[0, 1].set_title('DBSCAN Detection')
        axes[0, 1].legend()
        axes[0, 1].grid(True, alpha=0.3)
        
        # Isolation Forest
        axes[0, 2].scatter(data[data['iso_forest_anomaly']==0]['pca1'], data[data['iso_forest_anomaly']==0]['pca2'], 
                          c='cyan', alpha=0.6, s=50, label='Normal')
        axes[0, 2].scatter(data[data['iso_forest_anomaly']==1]['pca1'], data[data['iso_forest_anomaly']==1]['pca2'], 
                          c='purple', alpha=0.8, s=100, marker='X', label='Anomaly')
        axes[0, 2].set_title('Isolation Forest Detection')
        axes[0, 2].legend()
        axes[0, 2].grid(True, alpha=0.3)
        
        # LOF
        axes[1, 0].scatter(data[data['lof_anomaly']==0]['pca1'], data[data['lof_anomaly']==0]['pca2'], 
                          c='lime', alpha=0.6, s=50, label='Normal')
        axes[1, 0].scatter(data[data['lof_anomaly']==1]['pca1'], data[data['lof_anomaly']==1]['pca2'], 
                          c='brown', alpha=0.8, s=100, marker='X', label='Anomaly')
        axes[1, 0].set_title('LOF Detection')
        axes[1, 0].legend()
        axes[1, 0].grid(True, alpha=0.3)
        
        # Ensemble
        scatter = axes[1, 1].scatter(data['pca1'], data['pca2'], c=data['confidence_score'], 
                                     cmap='RdYlGn_r', s=100, alpha=0.7)
        axes[1, 1].set_title('Ensemble Confidence Score')
        plt.colorbar(scatter, ax=axes[1, 1])
        axes[1, 1].grid(True, alpha=0.3)
        
        # Anomaly votes distribution
        axes[1, 2].hist(data['anomaly_votes'], bins=5, edgecolor='black')
        axes[1, 2].set_title('Anomaly Votes Distribution')
        axes[1, 2].set_xlabel('Number of Algorithms Agreeing')
        axes[1, 2].set_ylabel('Count')
        axes[1, 2].grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(self.output_dir / 'comprehensive_analysis.png', dpi=self.config['visualization']['dpi'])
        plt.close()
        
        self.logger.info("Visualizations saved")
    
    def save_models(self):
        """Save trained models"""
        models_dir = self.output_dir / 'models'
        models_dir.mkdir(exist_ok=True)
        
        joblib.dump(self.scaler, models_dir / 'scaler.pkl')
        joblib.dump(self.label_encoder, models_dir / 'label_encoder.pkl')
        joblib.dump(self.pca, models_dir / 'pca.pkl')
        
        self.logger.info("Models saved")
    
    def run_pipeline(self, data_path: Path) -> pd.DataFrame:
        """Execute complete pipeline"""
        try:
            # Load data
            data = self.load_data(data_path)
            
            # Engineer features
            data_engineered = self.engineer_features(data)
            
            # Preprocess
            scaled_data, processed_data = self.preprocess_data(data_engineered)
            
            # Detect anomalies
            results = self.detect_anomalies(scaled_data, processed_data)
            
            # Ensemble voting
            results = self.ensemble_voting(results)
            
            # Explain anomalies
            self.explain_anomalies(results, data)
            
            # Visualize
            self.visualize_results(scaled_data, results)
            
            # Save results
            results.to_csv(self.output_dir / 'final_results.csv', index=False)
            
            # Save models
            self.save_models()
            
            # Generate summary
            self._generate_summary(results)
            
            self.logger.info("Pipeline completed successfully")
            return results
            
        except Exception as e:
            self.logger.error(f"Pipeline failed: {e}")
            raise
    
    def _generate_summary(self, results: pd.DataFrame):
        """Generate summary report"""
        summary = {
            'timestamp': self.timestamp,
            'total_records': len(results),
            'kmeans_anomalies': int(results['kmeans_anomaly'].sum()),
            'dbscan_anomalies': int(results['dbscan_anomaly'].sum()),
            'iso_forest_anomalies': int(results['iso_forest_anomaly'].sum()),
            'lof_anomalies': int(results['lof_anomaly'].sum()),
            'ensemble_anomalies': int(results['ensemble_anomaly'].sum()),
            'high_confidence_anomalies': int((results['anomaly_votes'] >= 3).sum()),
            'anomaly_rate': float(results['ensemble_anomaly'].mean())
        }
        
        with open(self.output_dir / 'summary.yaml', 'w') as f:
            yaml.dump(summary, f)
        
        self.logger.info(f"Summary: {summary}")


def main():
    """Main execution function"""
    config_path = Path('config/config.yaml')
    data_path = Path('anomaly/dataset.csv')
    
    pipeline = AnomalyDetectionPipeline(config_path)
    results = pipeline.run_pipeline(data_path)
    
    print(f"\n{'='*60}")
    print("ANOMALY DETECTION COMPLETED")
    print(f"{'='*60}")
    print(f"Total Records: {len(results)}")
    print(f"Ensemble Anomalies: {results['ensemble_anomaly'].sum()}")
    print(f"High Confidence: {(results['anomaly_votes'] >= 3).sum()}")
    print(f"Results saved to: {pipeline.output_dir}")
    print(f"{'='*60}\n")


if __name__ == '__main__':
    main()

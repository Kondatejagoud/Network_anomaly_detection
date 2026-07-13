"""
Synthetic Test Dataset Generator
Creates datasets with known anomalies for testing and validation
"""

import numpy as np
import pandas as pd
from pathlib import Path
from typing import Tuple

class SyntheticDataGenerator:
    """Generate synthetic network traffic data with controlled anomalies"""
    
    def __init__(self, random_state: int = 42):
        self.random_state = random_state
        np.random.seed(random_state)
    
    def generate_normal_traffic(self, n_samples: int = 1000) -> pd.DataFrame:
        """Generate normal network traffic patterns"""
        data = {
            'duration': np.random.gamma(2, 2, n_samples).astype(int),
            'protocol_type': np.random.choice(['tcp', 'udp', 'icmp'], n_samples, p=[0.7, 0.2, 0.1]),
            'src_bytes': np.random.lognormal(5, 1, n_samples).astype(int),
            'dst_bytes': np.random.lognormal(7, 1, n_samples).astype(int),
            'count': np.random.poisson(5, n_samples),
            'srv_count': np.random.poisson(5, n_samples)
        }
        return pd.DataFrame(data)
    
    def generate_dos_attack(self, n_samples: int = 50) -> pd.DataFrame:
        """Generate DoS attack patterns (high count, low bytes)"""
        data = {
            'duration': np.random.randint(10, 100, n_samples),
            'protocol_type': np.random.choice(['tcp'], n_samples),
            'src_bytes': np.random.randint(0, 50, n_samples),
            'dst_bytes': np.random.randint(0, 50, n_samples),
            'count': np.random.randint(1000, 10000, n_samples),
            'srv_count': np.random.randint(1000, 10000, n_samples)
        }
        return pd.DataFrame(data)
    
    def generate_port_scan(self, n_samples: int = 30) -> pd.DataFrame:
        """Generate port scan patterns (many connections, zero bytes)"""
        data = {
            'duration': np.zeros(n_samples),
            'protocol_type': np.random.choice(['tcp', 'udp'], n_samples),
            'src_bytes': np.zeros(n_samples),
            'dst_bytes': np.zeros(n_samples),
            'count': np.random.randint(100, 500, n_samples),
            'srv_count': np.random.randint(100, 500, n_samples)
        }
        return pd.DataFrame(data)
    
    def generate_data_exfiltration(self, n_samples: int = 20) -> pd.DataFrame:
        """Generate data exfiltration patterns (very high bytes)"""
        data = {
            'duration': np.random.randint(50, 200, n_samples),
            'protocol_type': np.random.choice(['tcp'], n_samples),
            'src_bytes': np.random.randint(50000, 100000, n_samples),
            'dst_bytes': np.random.randint(1000, 5000, n_samples),
            'count': np.random.randint(10, 50, n_samples),
            'srv_count': np.random.randint(10, 50, n_samples)
        }
        return pd.DataFrame(data)
    
    def generate_complete_dataset(
        self, 
        n_normal: int = 1000,
        n_dos: int = 50,
        n_port_scan: int = 30,
        n_exfiltration: int = 20
    ) -> Tuple[pd.DataFrame, pd.Series]:
        """Generate complete dataset with multiple anomaly types"""
        
        # Generate each type
        normal = self.generate_normal_traffic(n_normal)
        dos = self.generate_dos_attack(n_dos)
        port_scan = self.generate_port_scan(n_port_scan)
        exfiltration = self.generate_data_exfiltration(n_exfiltration)
        
        # Add labels
        normal['label'] = 'normal'
        dos['label'] = 'dos'
        port_scan['label'] = 'port_scan'
        exfiltration['label'] = 'exfiltration'
        
        # Combine
        df = pd.concat([normal, dos, port_scan, exfiltration], ignore_index=True)
        
        # Shuffle
        df = df.sample(frac=1, random_state=self.random_state).reset_index(drop=True)
        
        # Create binary ground truth
        ground_truth = (df['label'] != 'normal').astype(int)
        
        return df, ground_truth
    
    def save_dataset(self, output_path: Path, include_labels: bool = False):
        """Generate and save dataset"""
        df, ground_truth = self.generate_complete_dataset()
        
        if include_labels:
            df['ground_truth'] = ground_truth
        else:
            # Remove label column for realistic testing
            df = df.drop('label', axis=1)
        
        df.to_csv(output_path, index=False)
        print(f"Generated dataset saved to {output_path}")
        print(f"Total samples: {len(df)}")
        print(f"Anomalies: {ground_truth.sum()} ({ground_truth.mean()*100:.1f}%)")
        
        return df


def main():
    """Generate test datasets"""
    generator = SyntheticDataGenerator()
    
    # Generate training dataset (no labels)
    output_dir = Path('test_data')
    output_dir.mkdir(exist_ok=True)
    
    print("Generating training dataset...")
    generator.save_dataset(output_dir / 'train_data.csv', include_labels=False)
    
    print("\nGenerating test dataset with labels...")
    generator.save_dataset(output_dir / 'test_data_labeled.csv', include_labels=True)
    
    print("\nGenerating small validation dataset...")
    generator_small = SyntheticDataGenerator()
    df, gt = generator_small.generate_complete_dataset(n_normal=100, n_dos=10, n_port_scan=5, n_exfiltration=5)
    df['ground_truth'] = gt
    df.to_csv(output_dir / 'validation_data.csv', index=False)
    print(f"Validation dataset saved with {len(df)} samples")


if __name__ == '__main__':
    main()

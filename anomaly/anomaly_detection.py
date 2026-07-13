# ==========================================
# Network Traffic Anomaly Detection
# Enhanced Visualization Version
# ==========================================

import os
os.environ["OMP_NUM_THREADS"] = "1"

import matplotlib
matplotlib.use("TkAgg")

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.cluster import KMeans, DBSCAN
from sklearn.decomposition import PCA

# ==========================================
# 1. Load Dataset
# ==========================================
data = pd.read_csv("dataset.csv")

print("Dataset Shape:", data.shape)
print(data.head())

# ==========================================
# 2. Preprocessing
# ==========================================
le = LabelEncoder()
data["protocol_type"] = le.fit_transform(data["protocol_type"])
data.fillna(0, inplace=True)

scaler = StandardScaler()
scaled_data = scaler.fit_transform(data)

# ==========================================
# 3. K-MEANS
# ==========================================
kmeans = KMeans(n_clusters=2, random_state=42)
data["KMeans_Cluster"] = kmeans.fit_predict(scaled_data)

anomaly_cluster = data["KMeans_Cluster"].value_counts().idxmin()
data["KMeans_Anomaly"] = (data["KMeans_Cluster"] == anomaly_cluster).astype(int)

print("K-Means Anomalies:", data["KMeans_Anomaly"].sum())

# ==========================================
# 4. DBSCAN
# ==========================================
dbscan = DBSCAN(eps=1.5, min_samples=5)
data["DBSCAN_Cluster"] = dbscan.fit_predict(scaled_data)
data["DBSCAN_Anomaly"] = (data["DBSCAN_Cluster"] == -1).astype(int)

print("DBSCAN Anomalies:", data["DBSCAN_Anomaly"].sum())

# ==========================================
# 5. PCA
# ==========================================
pca = PCA(n_components=2)
pca_result = pca.fit_transform(scaled_data)
data["PCA1"] = pca_result[:, 0]
data["PCA2"] = pca_result[:, 1]

# ==========================================
# 6. ADVANCED VISUALIZATION
# ==========================================
sns.set(style="white", font_scale=1.3)

# ---------- K-MEANS WINDOW ----------
plt.figure(figsize=(9, 7))

# Normal traffic (background)
plt.scatter(
    data.loc[data["KMeans_Anomaly"] == 0, "PCA1"],
    data.loc[data["KMeans_Anomaly"] == 0, "PCA2"],
    c="#a5d6a7",
    s=60,
    alpha=0.6,
    label="Normal Traffic"
)

# Anomalies (highlighted)
plt.scatter(
    data.loc[data["KMeans_Anomaly"] == 1, "PCA1"],
    data.loc[data["KMeans_Anomaly"] == 1, "PCA2"],
    c="#d32f2f",
    s=140,
    edgecolors="black",
    marker="X",
    label="Anomalies"
)

plt.title("K-Means Based Network Traffic Anomaly Detection", weight="bold")
plt.xlabel("Principal Component 1")
plt.ylabel("Principal Component 2")
plt.legend()
plt.grid(True, linestyle="--", alpha=0.4)
plt.tight_layout()
plt.show()

# ---------- DBSCAN WINDOW ----------
plt.figure(figsize=(9, 7))

# Normal traffic
plt.scatter(
    data.loc[data["DBSCAN_Anomaly"] == 0, "PCA1"],
    data.loc[data["DBSCAN_Anomaly"] == 0, "PCA2"],
    c="#90caf9",
    s=60,
    alpha=0.6,
    label="Normal Traffic"
)

# Anomalies
plt.scatter(
    data.loc[data["DBSCAN_Anomaly"] == 1, "PCA1"],
    data.loc[data["DBSCAN_Anomaly"] == 1, "PCA2"],
    c="#ff6f00",
    s=140,
    edgecolors="black",
    marker="X",
    label="Anomalies"
)

plt.title("DBSCAN Based Network Traffic Anomaly Detection", weight="bold")
plt.xlabel("Principal Component 1")
plt.ylabel("Principal Component 2")
plt.legend()
plt.grid(True, linestyle="--", alpha=0.4)
plt.tight_layout()
plt.show()

# ==========================================
# 7. Save Results
# ==========================================
data.to_csv("anomaly_detection_results.csv", index=False)
print("Results saved successfully")

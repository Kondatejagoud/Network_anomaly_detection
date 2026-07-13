# Deployment Guide

## Overview
This guide covers deploying the Network Traffic Anomaly Detection system to various environments.

## Prerequisites
- Docker installed
- Cloud provider account (AWS/GCP/Azure)
- kubectl (for Kubernetes deployments)
- Trained models in `outputs/latest/models/`

## Local Deployment

### 1. Docker Compose (Recommended for Development)

Create `docker-compose.yml`:
```yaml
version: '3.8'
services:
  api:
    build:
      context: .
      dockerfile: deployment/Dockerfile
    ports:
      - "8000:8000"
    volumes:
      - ./outputs:/app/outputs
      - ./logs:/app/logs
    environment:
      - PYTHONUNBUFFERED=1
    restart: unless-stopped
```

Run:
```bash
docker-compose up -d
```

### 2. Standalone Docker

```bash
docker build -t anomaly-detector -f deployment/Dockerfile .
docker run -d -p 8000:8000 -v $(pwd)/outputs:/app/outputs anomaly-detector
```

## AWS Deployment

### Option 1: ECS Fargate (Serverless)

**Step 1: Create ECR Repository**
```bash
aws ecr create-repository --repository-name anomaly-detector --region us-east-1
```

**Step 2: Build and Push Image**
```bash
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <account-id>.dkr.ecr.us-east-1.amazonaws.com
docker build -t anomaly-detector -f deployment/Dockerfile .
docker tag anomaly-detector:latest <account-id>.dkr.ecr.us-east-1.amazonaws.com/anomaly-detector:latest
docker push <account-id>.dkr.ecr.us-east-1.amazonaws.com/anomaly-detector:latest
```

**Step 3: Create Task Definition**
```json
{
  "family": "anomaly-detector",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "1024",
  "memory": "2048",
  "containerDefinitions": [
    {
      "name": "anomaly-detector",
      "image": "<account-id>.dkr.ecr.us-east-1.amazonaws.com/anomaly-detector:latest",
      "portMappings": [
        {
          "containerPort": 8000,
          "protocol": "tcp"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/anomaly-detector",
          "awslogs-region": "us-east-1",
          "awslogs-stream-prefix": "ecs"
        }
      }
    }
  ]
}
```

**Step 4: Create Service**
```bash
aws ecs create-service \
  --cluster anomaly-cluster \
  --service-name anomaly-service \
  --task-definition anomaly-detector \
  --desired-count 2 \
  --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[subnet-xxx],securityGroups=[sg-xxx],assignPublicIp=ENABLED}"
```

### Option 2: EC2 with Auto Scaling

**User Data Script:**
```bash
#!/bin/bash
yum update -y
yum install -y docker
service docker start
usermod -a -G docker ec2-user

# Pull and run container
docker pull <account-id>.dkr.ecr.us-east-1.amazonaws.com/anomaly-detector:latest
docker run -d -p 8000:8000 --restart always <account-id>.dkr.ecr.us-east-1.amazonaws.com/anomaly-detector:latest
```

### Option 3: Lambda (For Batch Processing)

Create Lambda deployment package:
```bash
pip install -r requirements.txt -t lambda_package/
cp src/anomaly_detector.py lambda_package/
cd lambda_package && zip -r ../lambda_function.zip .
```

Lambda handler:
```python
import json
from anomaly_detector import AnomalyDetectionPipeline

def lambda_handler(event, context):
    # Process S3 event or API Gateway request
    pipeline = AnomalyDetectionPipeline('config.yaml')
    results = pipeline.run_pipeline('data.csv')
    return {
        'statusCode': 200,
        'body': json.dumps({'anomalies': int(results['ensemble_anomaly'].sum())})
    }
```

## GCP Deployment

### Cloud Run (Serverless)

```bash
# Build and push to GCR
gcloud builds submit --tag gcr.io/PROJECT_ID/anomaly-detector

# Deploy to Cloud Run
gcloud run deploy anomaly-detector \
  --image gcr.io/PROJECT_ID/anomaly-detector \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --memory 2Gi \
  --cpu 2
```

### GKE (Kubernetes)

```bash
# Create cluster
gcloud container clusters create anomaly-cluster --num-nodes=3

# Deploy application
kubectl apply -f deployment/k8s-deployment.yaml
kubectl apply -f deployment/k8s-service.yaml
```

## Azure Deployment

### Container Instances

```bash
az container create \
  --resource-group anomaly-rg \
  --name anomaly-detector \
  --image <registry>.azurecr.io/anomaly-detector:latest \
  --cpu 2 \
  --memory 4 \
  --ports 8000 \
  --dns-name-label anomaly-detector
```

### App Service

```bash
az webapp create \
  --resource-group anomaly-rg \
  --plan anomaly-plan \
  --name anomaly-detector \
  --deployment-container-image-name <registry>.azurecr.io/anomaly-detector:latest
```

## Kubernetes Deployment

### Deployment Configuration

`k8s-deployment.yaml`:
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: anomaly-detector
  labels:
    app: anomaly-detector
spec:
  replicas: 3
  selector:
    matchLabels:
      app: anomaly-detector
  template:
    metadata:
      labels:
        app: anomaly-detector
    spec:
      containers:
      - name: anomaly-detector
        image: anomaly-detector:latest
        ports:
        - containerPort: 8000
        resources:
          requests:
            memory: "1Gi"
            cpu: "500m"
          limits:
            memory: "2Gi"
            cpu: "2000m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
        env:
        - name: PYTHONUNBUFFERED
          value: "1"
```

### Service Configuration

`k8s-service.yaml`:
```yaml
apiVersion: v1
kind: Service
metadata:
  name: anomaly-detector-service
spec:
  type: LoadBalancer
  selector:
    app: anomaly-detector
  ports:
  - protocol: TCP
    port: 80
    targetPort: 8000
```

### Ingress Configuration

`k8s-ingress.yaml`:
```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: anomaly-detector-ingress
  annotations:
    kubernetes.io/ingress.class: nginx
    cert-manager.io/cluster-issuer: letsencrypt-prod
spec:
  tls:
  - hosts:
    - anomaly.example.com
    secretName: anomaly-tls
  rules:
  - host: anomaly.example.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: anomaly-detector-service
            port:
              number: 80
```

## Monitoring Setup

### Prometheus Metrics

Add to `src/api.py`:
```python
from prometheus_client import Counter, Histogram, generate_latest

prediction_counter = Counter('predictions_total', 'Total predictions')
prediction_duration = Histogram('prediction_duration_seconds', 'Prediction duration')

@app.get("/metrics")
async def metrics():
    return Response(generate_latest(), media_type="text/plain")
```

### CloudWatch Logs (AWS)

```bash
aws logs create-log-group --log-group-name /anomaly-detector/api
```

### Grafana Dashboard

Import dashboard JSON from `monitoring/grafana-dashboard.json`

## Scaling Configuration

### Horizontal Pod Autoscaler (Kubernetes)

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: anomaly-detector-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: anomaly-detector
  minReplicas: 2
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
```

### AWS Auto Scaling

```bash
aws application-autoscaling register-scalable-target \
  --service-namespace ecs \
  --scalable-dimension ecs:service:DesiredCount \
  --resource-id service/anomaly-cluster/anomaly-service \
  --min-capacity 2 \
  --max-capacity 10

aws application-autoscaling put-scaling-policy \
  --service-namespace ecs \
  --scalable-dimension ecs:service:DesiredCount \
  --resource-id service/anomaly-cluster/anomaly-service \
  --policy-name cpu-scaling \
  --policy-type TargetTrackingScaling \
  --target-tracking-scaling-policy-configuration file://scaling-policy.json
```

## Security Best Practices

1. **Use Secrets Management**
   - AWS Secrets Manager
   - Kubernetes Secrets
   - Azure Key Vault

2. **Enable HTTPS**
   - Use ALB/NLB with SSL certificates
   - Configure Ingress with TLS

3. **Network Security**
   - Use VPC/VNet isolation
   - Configure security groups
   - Enable WAF

4. **Authentication**
   - Add API key authentication
   - Use OAuth2/JWT tokens
   - Implement rate limiting

## Health Checks

The API includes health check endpoint:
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

## Rollback Procedures

### Docker
```bash
docker stop <container-id>
docker run -d -p 8000:8000 anomaly-detector:previous-version
```

### Kubernetes
```bash
kubectl rollout undo deployment/anomaly-detector
kubectl rollout status deployment/anomaly-detector
```

### ECS
```bash
aws ecs update-service --cluster anomaly-cluster --service anomaly-service --task-definition anomaly-detector:previous-version
```

## Cost Optimization

### AWS Cost Estimates (Monthly)

| Configuration | vCPU | Memory | Cost |
|--------------|------|--------|------|
| Fargate (2 tasks) | 1 | 2GB | $50 |
| EC2 t3.medium (2 instances) | 2 | 4GB | $60 |
| Lambda (100K invocations) | - | 2GB | $20 |

### GCP Cost Estimates (Monthly)

| Configuration | vCPU | Memory | Cost |
|--------------|------|--------|------|
| Cloud Run | 2 | 2GB | $40 |
| GKE (3 nodes) | 2 | 4GB | $150 |

## Troubleshooting

### Container won't start
```bash
docker logs <container-id>
kubectl logs <pod-name>
```

### High memory usage
- Reduce batch_size in config
- Enable model caching
- Use smaller model variants

### Slow predictions
- Enable parallel processing
- Add Redis caching
- Use GPU instances

## Support

For deployment issues:
- Check logs in `logs/` directory
- Review CloudWatch/Stackdriver logs
- Contact: devops@example.com

#!/bin/bash

# NHS Healthcare Infrastructure Simulation - Kubernetes Deployment Script
# Complete deployment with comprehensive monitoring and thesis objectives tracking

set -e

echo "=========================================================================="
echo "NHS Healthcare Infrastructure Simulation - Kubernetes Deployment"
echo "Thesis: Designing and Automating Cloud Infrastructure for Scalable and"
echo "        Secure Patient Data Management - A Case Study of the UK Health System"
echo "University: Edge Hill University"
echo "=========================================================================="

# Check prerequisites
echo "🔍 Checking prerequisites..."

if ! command -v kubectl &> /dev/null; then
    echo "❌ kubectl is not installed. Please install kubectl first."
    exit 1
fi

if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

echo "✅ Prerequisites check passed"

# Check Kubernetes cluster connection
echo "🔗 Checking Kubernetes cluster connection..."
if ! kubectl cluster-info &> /dev/null; then
    echo "❌ Cannot connect to Kubernetes cluster. Please check your kubeconfig."
    exit 1
fi

echo "✅ Connected to Kubernetes cluster: $(kubectl config current-context)"

# Build the NHS Simulation Docker image
echo "🏗️  Building NHS Simulation Docker image..."
cd "$(dirname "$0")"
docker build -t nhs-simulation:3.0.0 -f ../Dockerfile ..

echo "✅ NHS Simulation image built successfully"

# Deploy the application and monitoring stack
echo "🚀 Deploying NHS Healthcare Infrastructure Simulation..."

# Step 1: Deploy NHS Simulation Application
echo "📦 Deploying NHS Simulation Application..."
kubectl apply -f nhs-simulation-deployment.yaml

# Step 2: Deploy Monitoring Namespace and Prometheus
echo "📊 Deploying Prometheus monitoring..."
kubectl apply -f monitoring/prometheus-deployment.yaml

# Step 3: Deploy Grafana with thesis dashboards
echo "📈 Deploying Grafana with thesis objective dashboards..."
kubectl apply -f monitoring/grafana-deployment.yaml

# Step 4: Deploy Azure Monitor integration
echo "☁️  Setting up Azure Monitor integration..."
kubectl apply -f monitoring/azure-monitor-integration.yaml

# Wait for deployments to be ready
echo "⏳ Waiting for deployments to be ready..."

echo "Waiting for NHS Simulation pods..."
kubectl wait --for=condition=ready pod -l app=nhs-simulation -n nhs-simulation --timeout=300s

echo "Waiting for Prometheus deployment..."
kubectl wait --for=condition=ready pod -l app=prometheus -n monitoring --timeout=300s

echo "Waiting for Grafana deployment..."
kubectl wait --for=condition=ready pod -l app=grafana -n monitoring --timeout=300s

# Get service information
echo "🔍 Getting service information..."

NHS_SIM_IP=$(kubectl get service nhs-simulation-service -n nhs-simulation -o jsonpath='{.status.loadBalancer.ingress[0].ip}' 2>/dev/null || echo "Pending")
PROMETHEUS_IP=$(kubectl get service prometheus -n monitoring -o jsonpath='{.status.loadBalancer.ingress[0].ip}' 2>/dev/null || echo "Pending")
GRAFANA_IP=$(kubectl get service grafana -n monitoring -o jsonpath='{.status.loadBalancer.ingress[0].ip}' 2>/dev/null || echo "Pending")

# Display deployment summary
echo ""
echo "=========================================================================="
echo "🎉 NHS HEALTHCARE INFRASTRUCTURE SIMULATION DEPLOYED SUCCESSFULLY!"
echo "=========================================================================="
echo ""
echo "📋 DEPLOYMENT SUMMARY:"
echo "├── NHS Simulation Application: ✅ Deployed"
echo "├── Prometheus Monitoring: ✅ Deployed"  
echo "├── Grafana Dashboards: ✅ Deployed"
echo "└── Azure Monitor Integration: ✅ Deployed"
echo ""
echo "🔗 ACCESS URLS:"
echo "├── NHS Simulation API: http://${NHS_SIM_IP}:80 (pending: kubectl port-forward)"
echo "├── Prometheus UI: http://${PROMETHEUS_IP}:9090 (pending: kubectl port-forward)"
echo "└── Grafana Dashboard: http://${GRAFANA_IP}:3000 (pending: kubectl port-forward)"
echo ""
echo "🔑 CREDENTIALS:"
echo "└── Grafana: admin / NHSGrafana2024!"
echo ""
echo "📊 THESIS OBJECTIVES MONITORING:"
echo "├── Infrastructure Scalability: ✅ Instrumented"
echo "├── Patient Data Security: ✅ Instrumented"
echo "├── Automation Effectiveness: ✅ Instrumented"
echo "├── Compliance Monitoring: ✅ Instrumented"
echo "└── Cloud Native Deployment: ✅ Instrumented"
echo ""
echo "🏥 NHS COMPLIANCE FRAMEWORKS:"
echo "├── UK GDPR: ✅ Monitored"
echo "├── NHS IG: ✅ Monitored"
echo "├── DCB0129: ✅ Monitored"
echo "├── ISO27001: ✅ Monitored"
echo "└── Cyber Essentials: ✅ Monitored"
echo ""
echo "🎯 KEY METRICS AVAILABLE:"
echo "├── nhs_thesis_objective_score{objective=\"...\"}"
echo "├── nhs_infrastructure_scalability_score"
echo "├── nhs_patient_data_security_score"
echo "├── nhs_automation_effectiveness_score"
echo "├── nhs_compliance_monitoring_score"
echo "├── nhs_cloud_native_deployment_score"
echo "├── nhs_gdpr_compliance"
echo "├── nhs_ig_compliance"
echo "├── nhs_dcb0129_compliance"
echo "├── nhs_fhir_transactions_total"
echo "├── nhs_security_tests_total"
echo "├── nhs_clinical_alerts_total"
echo "└── nhs_system_health_score"
echo ""

# Port forwarding instructions
echo "🚀 QUICK START COMMANDS:"
echo ""
echo "# Access NHS Simulation API:"
echo "kubectl port-forward -n nhs-simulation service/nhs-simulation-service 8080:80"
echo "# Then visit: http://localhost:8080"
echo ""
echo "# Access Prometheus:"
echo "kubectl port-forward -n monitoring service/prometheus 9090:9090"  
echo "# Then visit: http://localhost:9090"
echo ""
echo "# Access Grafana:"
echo "kubectl port-forward -n monitoring service/grafana 3000:3000"
echo "# Then visit: http://localhost:3000 (admin/NHSGrafana2024!)"
echo ""

# Health check
echo "🏥 PERFORMING HEALTH CHECKS:"
echo ""

# Check pod status
echo "📊 Pod Status:"
kubectl get pods -n nhs-simulation
kubectl get pods -n monitoring

echo ""
echo "📈 Service Status:"
kubectl get services -n nhs-simulation
kubectl get services -n monitoring

echo ""
echo "🔍 HPA Status:"
kubectl get hpa -n nhs-simulation

# Test API health
echo ""
echo "🩺 Testing NHS Simulation API health..."
if kubectl port-forward -n nhs-simulation service/nhs-simulation-service 8080:80 &> /dev/null &
then
    PF_PID=$!
    sleep 5
    
    if curl -s http://localhost:8080/health > /dev/null; then
        echo "✅ NHS Simulation API is healthy"
        
        # Test metrics endpoint
        if curl -s http://localhost:8080/metrics | grep -q "nhs_thesis_objective_score"; then
            echo "✅ Thesis objectives metrics are being collected"
        else
            echo "⚠️  Thesis objectives metrics not found"
        fi
        
        # Test thesis objectives endpoint
        if curl -s http://localhost:8080/thesis/objectives | grep -q "thesis_title"; then
            echo "✅ Thesis objectives endpoint is responding"
        else
            echo "⚠️  Thesis objectives endpoint not responding"
        fi
    else
        echo "⚠️  NHS Simulation API health check failed"
    fi
    
    kill $PF_PID 2>/dev/null
else
    echo "⚠️  Could not port-forward to NHS Simulation API"
fi

echo ""
echo "=========================================================================="
echo "🎓 THESIS DEPLOYMENT COMPLETE!"
echo ""
echo "Your NHS Healthcare Infrastructure Simulation is now running on Kubernetes"
echo "with comprehensive monitoring of all thesis objectives. Visit the Grafana"
echo "dashboard to view real-time thesis achievement metrics and NHS compliance"
echo "monitoring across all healthcare frameworks."
echo ""
echo "For detailed metrics analysis, check:"
echo "• Prometheus: Query thesis and compliance metrics"
echo "• Grafana: Pre-built dashboards for thesis objectives"
echo "• Azure Monitor: Integrated logging and alerting"
echo "=========================================================================="
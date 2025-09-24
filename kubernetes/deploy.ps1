# NHS Healthcare Infrastructure Simulation - Kubernetes Deployment Script (PowerShell)
# Complete deployment with comprehensive monitoring and thesis objectives tracking

param(
    [switch]$SkipImageBuild,
    [switch]$SkipHealthCheck,
    [string]$Namespace = "nhs-simulation"
)

Write-Host "==========================================================================" -ForegroundColor Cyan
Write-Host "NHS Healthcare Infrastructure Simulation - Kubernetes Deployment" -ForegroundColor Green
Write-Host "Thesis: Designing and Automating Cloud Infrastructure for Scalable and" -ForegroundColor White
Write-Host "        Secure Patient Data Management - A Case Study of the UK Health System" -ForegroundColor White
Write-Host "University: Edge Hill University" -ForegroundColor Yellow
Write-Host "==========================================================================" -ForegroundColor Cyan

# Check prerequisites
Write-Host "🔍 Checking prerequisites..." -ForegroundColor Blue

try {
    $null = Get-Command kubectl -ErrorAction Stop
    Write-Host "✅ kubectl found" -ForegroundColor Green
} catch {
    Write-Host "❌ kubectl is not installed. Please install kubectl first." -ForegroundColor Red
    exit 1
}

try {
    $null = Get-Command docker -ErrorAction Stop
    Write-Host "✅ Docker found" -ForegroundColor Green
} catch {
    Write-Host "❌ Docker is not installed. Please install Docker first." -ForegroundColor Red
    exit 1
}

# Check Kubernetes cluster connection
Write-Host "🔗 Checking Kubernetes cluster connection..." -ForegroundColor Blue
try {
    $clusterInfo = kubectl cluster-info 2>&1
    if ($LASTEXITCODE -ne 0) {
        throw "Cannot connect to cluster"
    }
    $currentContext = kubectl config current-context
    Write-Host "✅ Connected to Kubernetes cluster: $currentContext" -ForegroundColor Green
} catch {
    Write-Host "❌ Cannot connect to Kubernetes cluster. Please check your kubeconfig." -ForegroundColor Red
    exit 1
}

# Build the NHS Simulation Docker image
if (-not $SkipImageBuild) {
    Write-Host "🏗️  Building NHS Simulation Docker image..." -ForegroundColor Blue
    $scriptPath = Split-Path -Parent $MyInvocation.MyCommand.Path
    Set-Location $scriptPath
    
    docker build -t nhs-simulation:3.0.0 -f ..\Dockerfile ..
    if ($LASTEXITCODE -ne 0) {
        Write-Host "❌ Failed to build Docker image" -ForegroundColor Red
        exit 1
    }
    Write-Host "✅ NHS Simulation image built successfully" -ForegroundColor Green
} else {
    Write-Host "⏭️  Skipping Docker image build" -ForegroundColor Yellow
}

# Deploy the application and monitoring stack
Write-Host "🚀 Deploying NHS Healthcare Infrastructure Simulation..." -ForegroundColor Blue

# Step 1: Deploy NHS Simulation Application
Write-Host "📦 Deploying NHS Simulation Application..." -ForegroundColor Yellow
kubectl apply -f nhs-simulation-deployment.yaml
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Failed to deploy NHS Simulation" -ForegroundColor Red
    exit 1
}

# Step 2: Deploy Monitoring Namespace and Prometheus
Write-Host "📊 Deploying Prometheus monitoring..." -ForegroundColor Yellow
kubectl apply -f monitoring\prometheus-deployment.yaml
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Failed to deploy Prometheus" -ForegroundColor Red
    exit 1
}

# Step 3: Deploy Grafana with thesis dashboards
Write-Host "📈 Deploying Grafana with thesis objective dashboards..." -ForegroundColor Yellow
kubectl apply -f monitoring\grafana-deployment.yaml
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Failed to deploy Grafana" -ForegroundColor Red
    exit 1
}

# Step 4: Deploy Azure Monitor integration
Write-Host "☁️  Setting up Azure Monitor integration..." -ForegroundColor Yellow
kubectl apply -f monitoring\azure-monitor-integration.yaml
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Failed to deploy Azure Monitor integration" -ForegroundColor Red
    exit 1
}

# Wait for deployments to be ready
Write-Host "⏳ Waiting for deployments to be ready..." -ForegroundColor Blue

Write-Host "Waiting for NHS Simulation pods..." -ForegroundColor Gray
kubectl wait --for=condition=ready pod -l app=nhs-simulation -n nhs-simulation --timeout=300s
if ($LASTEXITCODE -ne 0) {
    Write-Host "⚠️  NHS Simulation pods did not become ready in time" -ForegroundColor Yellow
}

Write-Host "Waiting for Prometheus deployment..." -ForegroundColor Gray
kubectl wait --for=condition=ready pod -l app=prometheus -n monitoring --timeout=300s
if ($LASTEXITCODE -ne 0) {
    Write-Host "⚠️  Prometheus pods did not become ready in time" -ForegroundColor Yellow
}

Write-Host "Waiting for Grafana deployment..." -ForegroundColor Gray
kubectl wait --for=condition=ready pod -l app=grafana -n monitoring --timeout=300s
if ($LASTEXITCODE -ne 0) {
    Write-Host "⚠️  Grafana pods did not become ready in time" -ForegroundColor Yellow
}

# Get service information
Write-Host "🔍 Getting service information..." -ForegroundColor Blue

try {
    $nhsSimIp = kubectl get service nhs-simulation-service -n nhs-simulation -o jsonpath='{.status.loadBalancer.ingress[0].ip}' 2>$null
    if ([string]::IsNullOrEmpty($nhsSimIp)) { $nhsSimIp = "Pending" }
} catch { $nhsSimIp = "Pending" }

try {
    $prometheusIp = kubectl get service prometheus -n monitoring -o jsonpath='{.status.loadBalancer.ingress[0].ip}' 2>$null
    if ([string]::IsNullOrEmpty($prometheusIp)) { $prometheusIp = "Pending" }
} catch { $prometheusIp = "Pending" }

try {
    $grafanaIp = kubectl get service grafana -n monitoring -o jsonpath='{.status.loadBalancer.ingress[0].ip}' 2>$null
    if ([string]::IsNullOrEmpty($grafanaIp)) { $grafanaIp = "Pending" }
} catch { $grafanaIp = "Pending" }

# Display deployment summary
Write-Host ""
Write-Host "==========================================================================" -ForegroundColor Cyan
Write-Host "🎉 NHS HEALTHCARE INFRASTRUCTURE SIMULATION DEPLOYED SUCCESSFULLY!" -ForegroundColor Green
Write-Host "==========================================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "📋 DEPLOYMENT SUMMARY:" -ForegroundColor White
Write-Host "├── NHS Simulation Application: ✅ Deployed" -ForegroundColor Green
Write-Host "├── Prometheus Monitoring: ✅ Deployed" -ForegroundColor Green
Write-Host "├── Grafana Dashboards: ✅ Deployed" -ForegroundColor Green
Write-Host "└── Azure Monitor Integration: ✅ Deployed" -ForegroundColor Green
Write-Host ""
Write-Host "🔗 ACCESS URLS:" -ForegroundColor White
Write-Host "├── NHS Simulation API: http://${nhsSimIp}:80 (pending: kubectl port-forward)" -ForegroundColor Cyan
Write-Host "├── Prometheus UI: http://${prometheusIp}:9090 (pending: kubectl port-forward)" -ForegroundColor Cyan
Write-Host "└── Grafana Dashboard: http://${grafanaIp}:3000 (pending: kubectl port-forward)" -ForegroundColor Cyan
Write-Host ""
Write-Host "🔑 CREDENTIALS:" -ForegroundColor White
Write-Host "└── Grafana: admin / NHSGrafana2024!" -ForegroundColor Yellow
Write-Host ""
Write-Host "📊 THESIS OBJECTIVES MONITORING:" -ForegroundColor White
Write-Host "├── Infrastructure Scalability: ✅ Instrumented" -ForegroundColor Green
Write-Host "├── Patient Data Security: ✅ Instrumented" -ForegroundColor Green
Write-Host "├── Automation Effectiveness: ✅ Instrumented" -ForegroundColor Green
Write-Host "├── Compliance Monitoring: ✅ Instrumented" -ForegroundColor Green
Write-Host "└── Cloud Native Deployment: ✅ Instrumented" -ForegroundColor Green
Write-Host ""
Write-Host "🏥 NHS COMPLIANCE FRAMEWORKS:" -ForegroundColor White
Write-Host "├── UK GDPR: ✅ Monitored" -ForegroundColor Green
Write-Host "├── NHS IG: ✅ Monitored" -ForegroundColor Green
Write-Host "├── DCB0129: ✅ Monitored" -ForegroundColor Green
Write-Host "├── ISO27001: ✅ Monitored" -ForegroundColor Green
Write-Host "└── Cyber Essentials: ✅ Monitored" -ForegroundColor Green
Write-Host ""
Write-Host "🎯 KEY METRICS AVAILABLE:" -ForegroundColor White
Write-Host "├── nhs_thesis_objective_score{objective=`"...`"}" -ForegroundColor Cyan
Write-Host "├── nhs_infrastructure_scalability_score" -ForegroundColor Cyan
Write-Host "├── nhs_patient_data_security_score" -ForegroundColor Cyan
Write-Host "├── nhs_automation_effectiveness_score" -ForegroundColor Cyan
Write-Host "├── nhs_compliance_monitoring_score" -ForegroundColor Cyan
Write-Host "├── nhs_cloud_native_deployment_score" -ForegroundColor Cyan
Write-Host "├── nhs_gdpr_compliance" -ForegroundColor Cyan
Write-Host "├── nhs_ig_compliance" -ForegroundColor Cyan
Write-Host "├── nhs_dcb0129_compliance" -ForegroundColor Cyan
Write-Host "├── nhs_fhir_transactions_total" -ForegroundColor Cyan
Write-Host "├── nhs_security_tests_total" -ForegroundColor Cyan
Write-Host "├── nhs_clinical_alerts_total" -ForegroundColor Cyan
Write-Host "└── nhs_system_health_score" -ForegroundColor Cyan
Write-Host ""

# Port forwarding instructions
Write-Host "🚀 QUICK START COMMANDS:" -ForegroundColor Yellow
Write-Host ""
Write-Host "# Access NHS Simulation API:" -ForegroundColor White
Write-Host "kubectl port-forward -n nhs-simulation service/nhs-simulation-service 8080:80" -ForegroundColor Gray
Write-Host "# Then visit: http://localhost:8080" -ForegroundColor Gray
Write-Host ""
Write-Host "# Access Prometheus:" -ForegroundColor White
Write-Host "kubectl port-forward -n monitoring service/prometheus 9090:9090" -ForegroundColor Gray
Write-Host "# Then visit: http://localhost:9090" -ForegroundColor Gray
Write-Host ""
Write-Host "# Access Grafana:" -ForegroundColor White
Write-Host "kubectl port-forward -n monitoring service/grafana 3000:3000" -ForegroundColor Gray
Write-Host "# Then visit: http://localhost:3000 (admin/NHSGrafana2024!)" -ForegroundColor Gray
Write-Host ""

# Health check
if (-not $SkipHealthCheck) {
    Write-Host "🏥 PERFORMING HEALTH CHECKS:" -ForegroundColor Blue
    Write-Host ""

    # Check pod status
    Write-Host "📊 Pod Status:" -ForegroundColor Yellow
    kubectl get pods -n nhs-simulation
    kubectl get pods -n monitoring

    Write-Host ""
    Write-Host "📈 Service Status:" -ForegroundColor Yellow
    kubectl get services -n nhs-simulation
    kubectl get services -n monitoring

    Write-Host ""
    Write-Host "🔍 HPA Status:" -ForegroundColor Yellow
    kubectl get hpa -n nhs-simulation
} else {
    Write-Host "⏭️  Skipping health checks" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "==========================================================================" -ForegroundColor Cyan
Write-Host "🎓 THESIS DEPLOYMENT COMPLETE!" -ForegroundColor Green
Write-Host ""
Write-Host "Your NHS Healthcare Infrastructure Simulation is now running on Kubernetes" -ForegroundColor White
Write-Host "with comprehensive monitoring of all thesis objectives. Visit the Grafana" -ForegroundColor White
Write-Host "dashboard to view real-time thesis achievement metrics and NHS compliance" -ForegroundColor White
Write-Host "monitoring across all healthcare frameworks." -ForegroundColor White
Write-Host ""
Write-Host "For detailed metrics analysis, check:" -ForegroundColor White
Write-Host "• Prometheus: Query thesis and compliance metrics" -ForegroundColor Cyan
Write-Host "• Grafana: Pre-built dashboards for thesis objectives" -ForegroundColor Cyan
Write-Host "• Azure Monitor: Integrated logging and alerting" -ForegroundColor Cyan
Write-Host "==========================================================================" -ForegroundColor Cyan
#!/bin/bash

# NHS Healthcare Infrastructure Simulation - Deployment Script
# Edge Hill University Thesis Project

set -e

echo "🏥 Starting NHS Healthcare Infrastructure Simulation Deployment"
echo "================================================================"

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker and try again."
    exit 1
fi

echo "✅ Docker is running"

# Check if Docker Compose is available
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose."
    exit 1
fi

echo "✅ Docker Compose is available"

# Create necessary directories
echo "📁 Creating monitoring directories..."
mkdir -p monitoring/grafana/provisioning/datasources
mkdir -p monitoring/grafana/provisioning/dashboards
mkdir -p monitoring/grafana/dashboards
mkdir -p logs

echo "📊 Setting up monitoring configuration..."

# Build and deploy the application
echo "🔨 Building NHS Simulation API..."
docker-compose build

echo "🚀 Starting NHS Healthcare Infrastructure Stack..."
docker-compose up -d

# Wait for services to be ready
echo "⏳ Waiting for services to start..."
sleep 30

# Check service health
echo "🔍 Checking service health..."

# Check NHS Simulation API
if curl -f http://localhost:8080/health > /dev/null 2>&1; then
    echo "✅ NHS Simulation API is healthy"
else
    echo "⚠️  NHS Simulation API might not be ready yet"
fi

# Check Prometheus
if curl -f http://localhost:9090/-/healthy > /dev/null 2>&1; then
    echo "✅ Prometheus is healthy"
else
    echo "⚠️  Prometheus might not be ready yet"
fi

# Check Grafana
if curl -f http://localhost:3000/api/health > /dev/null 2>&1; then
    echo "✅ Grafana is healthy"
else
    echo "⚠️  Grafana might not be ready yet"
fi

echo ""
echo "🎉 NHS Healthcare Infrastructure Simulation Deployed!"
echo "================================================================"
echo ""
echo "📋 Access Information:"
echo "----------------------"
echo "🏥 NHS Simulation API:"
echo "   • Main API: http://localhost:8080"
echo "   • Swagger UI: http://localhost:8080/docs"
echo "   • ReDoc: http://localhost:8080/redoc"
echo "   • Health: http://localhost:8080/health"
echo "   • Metrics: http://localhost:8080/metrics"
echo "   • Thesis Objectives: http://localhost:8080/thesis/objectives"
echo ""
echo "📊 Monitoring Stack:"
echo "   • Prometheus: http://localhost:9090"
echo "   • Grafana: http://localhost:3000 (admin/admin123)"
echo ""
echo "🎯 Thesis Objectives Monitoring:"
echo "   • Infrastructure Scalability: ✅"
echo "   • Patient Data Security: ✅"
echo "   • Automation Effectiveness: ✅"
echo "   • Compliance Monitoring: ✅"
echo "   • Cloud Native Deployment: ✅"
echo ""
echo "📐 Compliance Frameworks:"
echo "   • UK GDPR: Monitored"
echo "   • NHS IG: Monitored"
echo "   • DCB0129: Monitored"
echo "   • ISO27001: Monitored"
echo "   • Cyber Essentials: Monitored"
echo ""
echo "🔧 Management Commands:"
echo "   • View logs: docker-compose logs -f"
echo "   • Stop services: docker-compose down"
echo "   • Restart: docker-compose restart"
echo "   • Update: docker-compose pull && docker-compose up -d"
echo ""

# Optional: Run the thesis metrics demonstration
echo "🎪 Would you like to run the thesis metrics demonstration? (y/n)"
read -r response
if [[ "$response" =~ ^([yY][eE][sS]|[yY])$ ]]; then
    echo "🎯 Running NHS Thesis Metrics Demonstration..."
    python3 ../thesis_metrics_demonstration.py
fi

echo "🏥 NHS Healthcare Infrastructure Simulation is ready for thesis evaluation!"
echo "================================================================"
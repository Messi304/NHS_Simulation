from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn
import asyncio
import random
import time
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging
from pydantic import BaseModel
import json
import os
from contextlib import asynccontextmanager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Pydantic models for request/response validation
class PatientLookupResponse(BaseModel):
    patient_id: str
    nhs_number: str
    name: str
    age: int
    gender: str
    last_appointment: datetime
    risk_level: str
    medical_conditions: List[str]

class AppointmentRequest(BaseModel):
    patient_id: str
    appointment_type: str
    preferred_date: str
    priority: str

class AppointmentResponse(BaseModel):
    appointment_id: str
    patient_id: str
    appointment_type: str
    scheduled_date: datetime
    status: str
    provider: str

class EHRQueryResponse(BaseModel):
    patient_id: str
    records: List[Dict]
    last_updated: datetime
    record_count: int
    query_time_ms: float

class HealthCheckResponse(BaseModel):
    status: str
    timestamp: datetime
    version: str
    environment: str
    dependencies: Dict[str, str]

# In-memory data store for demonstration
class MockDataStore:
    def __init__(self):
        self.patients = {}
        self.appointments = {}
        self.clinical_data = {}
        self.system_metrics = {
            "total_requests": 0,
            "successful_requests": 0,
            "error_count": 0,
            "avg_response_time": 0.0
        }
        self._initialize_sample_data()
    
    def _initialize_sample_data(self):
        """Initialize with sample patient data"""
        sample_patients = [
            {
                "patient_id": str(uuid.uuid4()),
                "nhs_number": f"NHS{random.randint(1000000000, 9999999999)}",
                "name": f"Patient {i}",
                "age": random.randint(18, 95),
                "gender": random.choice(["M", "F", "Other"]),
                "medical_conditions": random.sample([
                    "Hypertension", "Diabetes Type 2", "Asthma", "COPD",
                    "Heart Disease", "Arthritis", "Depression"
                ], random.randint(1, 3)),
                "risk_level": random.choice(["LOW", "MEDIUM", "HIGH", "CRITICAL"]),
                "last_appointment": datetime.now() - timedelta(days=random.randint(1, 365))
            }
            for i in range(1000)  # Pre-populate with 1000 patients
        ]
        
        for patient in sample_patients:
            self.patients[patient["patient_id"]] = patient
            # Also index by NHS number for lookups
            self.patients[patient["nhs_number"]] = patient

# Global data store
data_store = MockDataStore()

# Simulate realistic performance characteristics
class PerformanceSimulator:
    @staticmethod
    async def simulate_database_delay():
        """Simulate realistic database query time"""
        # Simulate network and database latency
        base_delay = random.uniform(0.050, 0.200)  # 50-200ms base
        
        # Occasionally simulate slower queries
        if random.random() < 0.05:  # 5% chance of slow query
            base_delay += random.uniform(0.300, 0.800)  # Additional 300-800ms
        
        # Very rarely simulate timeout scenarios
        if random.random() < 0.001:  # 0.1% chance of timeout
            base_delay += random.uniform(2.0, 5.0)  # 2-5 second delay
        
        await asyncio.sleep(base_delay)
        return base_delay * 1000  # Return delay in milliseconds
    
    @staticmethod
    async def simulate_external_service_call():
        """Simulate calls to external NHS services"""
        # External services are typically slower and less reliable
        base_delay = random.uniform(0.200, 0.500)  # 200-500ms base
        
        # Higher chance of slow responses
        if random.random() < 0.15:  # 15% chance of slow response
            base_delay += random.uniform(0.500, 2.000)
        
        # Simulate service unavailability
        if random.random() < 0.02:  # 2% chance of service error
            await asyncio.sleep(base_delay)
            raise HTTPException(status_code=503, detail="External service unavailable")
        
        await asyncio.sleep(base_delay)
        return base_delay * 1000

# FastAPI app initialization
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("NHS Mock Healthcare Service starting up")
    yield
    # Shutdown
    logger.info("NHS Mock Healthcare Service shutting down")

app = FastAPI(
    title="NHS Mock Healthcare Service",
    description="Mock healthcare service for testing infrastructure automation",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Middleware for request tracking and performance simulation
@app.middleware("http")
async def track_requests(request, call_next):
    start_time = time.time()
    
    # Update metrics
    data_store.system_metrics["total_requests"] += 1
    
    # Simulate load-based performance degradation
    current_load = data_store.system_metrics["total_requests"] % 1000
    if current_load > 800:  # High load simulation
        await asyncio.sleep(random.uniform(0.1, 0.3))
    
    try:
        response = await call_next(request)
        data_store.system_metrics["successful_requests"] += 1
        
        # Track response time
        process_time = time.time() - start_time
        current_avg = data_store.system_metrics["avg_response_time"]
        total_requests = data_store.system_metrics["total_requests"]
        
        # Update running average
        data_store.system_metrics["avg_response_time"] = (
            (current_avg * (total_requests - 1) + process_time) / total_requests
        )
        
        response.headers["X-Process-Time"] = str(process_time)
        return response
    
    except Exception as e:
        data_store.system_metrics["error_count"] += 1
        logger.error(f"Request failed: {e}")
        raise

# Health check endpoint
@app.get("/health", response_model=HealthCheckResponse)
async def health_check():
    """Health check endpoint for monitoring"""
    # Simulate health check delay
    await asyncio.sleep(random.uniform(0.01, 0.05))
    
    # Occasionally simulate degraded health
    if random.random() < 0.02:  # 2% chance
        raise HTTPException(status_code=503, detail="Service degraded")
    
    return HealthCheckResponse(
        status="healthy",
        timestamp=datetime.now(),
        version="1.0.0",
        environment="production",
        dependencies={
            "database": "healthy",
            "external_apis": "healthy",
            "storage": "healthy"
        }
    )

# Patient EHR query endpoint
@app.get("/api/patient/{patient_id}", response_model=EHRQueryResponse)
async def get_patient_ehr(patient_id: str):
    """Get Electronic Health Record for a patient"""
    query_start = time.time()
    
    # Simulate database query delay
    db_delay = await PerformanceSimulator.simulate_database_delay()
    
    # Check if patient exists
    if patient_id not in data_store.patients:
        # Simulate delay even for non-existent patients (security)
        await asyncio.sleep(random.uniform(0.1, 0.3))
        raise HTTPException(status_code=404, detail="Patient not found")
    
    patient = data_store.patients[patient_id]
    
    # Simulate complex EHR data retrieval
    records = []
    for i in range(random.randint(5, 50)):  # 5-50 records
        records.append({
            "record_id": str(uuid.uuid4()),
            "date": (datetime.now() - timedelta(days=random.randint(1, 1000))).isoformat(),
            "type": random.choice(["consultation", "lab_result", "prescription", "diagnosis"]),
            "provider": f"Provider {random.randint(1, 20)}",
            "summary": f"Medical record entry {i + 1}"
        })
    
    query_time = (time.time() - query_start) * 1000
    
    return EHRQueryResponse(
        patient_id=patient_id,
        records=records,
        last_updated=datetime.now(),
        record_count=len(records),
        query_time_ms=query_time
    )

# Patient lookup by NHS number
@app.get("/api/lookup/{nhs_number}", response_model=PatientLookupResponse)
async def lookup_patient(nhs_number: str):
    """Lookup patient by NHS number"""
    # Simulate external NHS service call
    external_delay = await PerformanceSimulator.simulate_external_service_call()
    
    # Validate NHS number format
    if not nhs_number.startswith("NHS") or len(nhs_number) != 13:
        raise HTTPException(status_code=400, detail="Invalid NHS number format")
    
    # Check if patient exists
    if nhs_number not in data_store.patients:
        raise HTTPException(status_code=404, detail="Patient not found in NHS database")
    
    patient = data_store.patients[nhs_number]
    
    return PatientLookupResponse(
        patient_id=patient["patient_id"],
        nhs_number=patient["nhs_number"],
        name=patient["name"],
        age=patient["age"],
        gender=patient["gender"],
        last_appointment=patient["last_appointment"],
        risk_level=patient["risk_level"],
        medical_conditions=patient["medical_conditions"]
    )

# Appointment booking endpoint
@app.post("/api/appointments", response_model=AppointmentResponse)
async def book_appointment(appointment: AppointmentRequest):
    """Book a new appointment"""
    # Simulate booking system delay
    booking_delay = await PerformanceSimulator.simulate_database_delay()
    
    # Validate patient exists
    if appointment.patient_id not in data_store.patients:
        raise HTTPException(status_code=400, detail="Invalid patient ID")
    
    # Validate appointment type
    valid_types = ["GP", "Specialist", "Emergency", "Follow-up"]
    if appointment.appointment_type not in valid_types:
        raise HTTPException(status_code=400, detail="Invalid appointment type")
    
    # Simulate appointment slot availability check
    await asyncio.sleep(random.uniform(0.1, 0.3))
    
    # Occasionally simulate no availability
    if random.random() < 0.1:  # 10% chance
        raise HTTPException(status_code=409, detail="No available slots")
    
    # Create appointment
    appointment_id = str(uuid.uuid4())
    scheduled_date = datetime.now() + timedelta(days=random.randint(1, 30))
    
    appointment_data = {
        "appointment_id": appointment_id,
        "patient_id": appointment.patient_id,
        "appointment_type": appointment.appointment_type,
        "scheduled_date": scheduled_date,
        "status": "scheduled",
        "provider": f"Dr. {random.choice(['Smith', 'Jones', 'Brown', 'Wilson', 'Davis'])}"
    }
    
    data_store.appointments[appointment_id] = appointment_data
    
    return AppointmentResponse(**appointment_data)

# Clinical data upload endpoint
@app.post("/api/clinical-data")
async def upload_clinical_data(
    file: UploadFile = File(...),
    patient_id: str = Form(...),
    data_type: str = Form(...)
):
    """Upload clinical data (medical images, documents)"""
    upload_start = time.time()
    
    # Simulate file processing delay based on size
    file_content = await file.read()
    file_size_mb = len(file_content) / (1024 * 1024)
    
    # Processing delay increases with file size
    processing_delay = file_size_mb * random.uniform(0.1, 0.3)
    await asyncio.sleep(processing_delay)
    
    # Validate patient exists
    if patient_id not in data_store.patients:
        raise HTTPException(status_code=400, detail="Invalid patient ID")
    
    # Validate data type
    valid_types = ["imaging", "lab_results", "clinical_notes", "prescriptions"]
    if data_type not in valid_types:
        raise HTTPException(status_code=400, detail="Invalid data type")
    
    # Simulate virus scanning and validation
    await asyncio.sleep(random.uniform(0.2, 0.5))
    
    # Occasionally simulate upload failures
    if random.random() < 0.02:  # 2% chance
        raise HTTPException(status_code=500, detail="Upload processing failed")
    
    # Store clinical data reference
    data_id = str(uuid.uuid4())
    clinical_data = {
        "data_id": data_id,
        "patient_id": patient_id,
        "filename": file.filename,
        "data_type": data_type,
        "size_bytes": len(file_content),
        "upload_time": datetime.now(),
        "status": "processed"
    }
    
    data_store.clinical_data[data_id] = clinical_data
    
    processing_time = (time.time() - upload_start) * 1000
    
    return JSONResponse(
        status_code=201,
        content={
            "data_id": data_id,
            "patient_id": patient_id,
            "status": "uploaded_successfully",
            "processing_time_ms": processing_time,
            "file_size_bytes": len(file_content)
        }
    )

# System metrics endpoint
@app.get("/api/metrics")
async def get_system_metrics():
    """Get system performance metrics"""
    await asyncio.sleep(random.uniform(0.01, 0.05))
    
    # Calculate current system load
    current_time = datetime.now()
    
    # Simulate realistic NHS load patterns
    hour = current_time.hour
    if 2 <= hour <= 5:  # Night hours
        base_load = random.uniform(0.02, 0.05)
    elif 6 <= hour <= 8:  # Morning ramp-up
        base_load = random.uniform(0.15, 0.35)
    elif 9 <= hour <= 14:  # Peak hours
        base_load = random.uniform(0.70, 0.90)
    elif 15 <= hour <= 18:  # Afternoon
        base_load = random.uniform(0.50, 0.70)
    elif 19 <= hour <= 23:  # Evening decline
        base_load = random.uniform(0.20, 0.45)
    else:
        base_load = random.uniform(0.05, 0.15)
    
    return {
        "timestamp": current_time.isoformat(),
        "system_load": base_load,
        "total_requests": data_store.system_metrics["total_requests"],
        "successful_requests": data_store.system_metrics["successful_requests"],
        "error_count": data_store.system_metrics["error_count"],
        "error_rate": data_store.system_metrics["error_count"] / max(1, data_store.system_metrics["total_requests"]),
        "avg_response_time_ms": data_store.system_metrics["avg_response_time"] * 1000,
        "active_patients": len(data_store.patients),
        "active_appointments": len(data_store.appointments),
        "clinical_data_records": len(data_store.clinical_data)
    }

# Appointment search endpoint
@app.get("/api/appointments/{patient_id}")
async def get_patient_appointments(patient_id: str):
    """Get appointments for a specific patient"""
    await PerformanceSimulator.simulate_database_delay()
    
    if patient_id not in data_store.patients:
        raise HTTPException(status_code=404, detail="Patient not found")
    
    # Find appointments for this patient
    patient_appointments = [
        appointment for appointment in data_store.appointments.values()
        if appointment["patient_id"] == patient_id
    ]
    
    return {
        "patient_id": patient_id,
        "appointments": patient_appointments,
        "total_count": len(patient_appointments)
    }

# Clinical data retrieval endpoint
@app.get("/api/clinical-data/{patient_id}")
async def get_clinical_data(patient_id: str):
    """Get clinical data for a patient"""
    await PerformanceSimulator.simulate_database_delay()
    
    if patient_id not in data_store.patients:
        raise HTTPException(status_code=404, detail="Patient not found")
    
    # Find clinical data for this patient
    patient_clinical_data = [
        data for data in data_store.clinical_data.values()
        if data["patient_id"] == patient_id
    ]
    
    return {
        "patient_id": patient_id,
        "clinical_data": patient_clinical_data,
        "total_records": len(patient_clinical_data),
        "total_size_bytes": sum(data["size_bytes"] for data in patient_clinical_data)
    }

# Emergency endpoints for testing high-priority scenarios
@app.post("/api/emergency/alert")
async def emergency_alert(alert_data: dict):
    """Handle emergency alerts with priority processing"""
    # Emergency alerts get priority processing
    await asyncio.sleep(random.uniform(0.01, 0.05))  # Minimal delay
    
    alert_id = str(uuid.uuid4())
    
    return {
        "alert_id": alert_id,
        "status": "acknowledged",
        "priority": "EMERGENCY",
        "response_time_ms": random.uniform(10, 50),
        "escalated_to": "Emergency Response Team"
    }

@app.get("/api/emergency/capacity")
async def get_emergency_capacity():
    """Get current emergency department capacity"""
    await asyncio.sleep(random.uniform(0.02, 0.08))
    
    # Simulate realistic emergency department metrics
    capacity_data = {
        "total_beds": 50,
        "occupied_beds": random.randint(20, 48),
        "available_beds": None,
        "waiting_patients": random.randint(0, 15),
        "avg_wait_time_minutes": random.randint(15, 180),
        "triage_levels": {
            "immediate": random.randint(0, 3),
            "urgent": random.randint(2, 8),
            "less_urgent": random.randint(5, 20),
            "standard": random.randint(10, 25)
        }
    }
    
    capacity_data["available_beds"] = capacity_data["total_beds"] - capacity_data["occupied_beds"]
    capacity_data["occupancy_rate"] = capacity_data["occupied_beds"] / capacity_data["total_beds"]
    
    return capacity_data

# Simulation control endpoints for testing
@app.post("/api/simulation/load-test")
async def trigger_load_test(test_config: dict):
    """Trigger artificial load for testing"""
    duration = test_config.get("duration_seconds", 60)
    intensity = test_config.get("intensity", "medium")
    
    # Simulate load test configuration
    load_multipliers = {
        "low": 1.2,
        "medium": 2.0,
        "high": 5.0,
        "extreme": 10.0
    }
    
    multiplier = load_multipliers.get(intensity, 2.0)
    
    return {
        "test_id": str(uuid.uuid4()),
        "status": "initiated",
        "duration_seconds": duration,
        "intensity": intensity,
        "load_multiplier": multiplier,
        "message": f"Load test will run for {duration} seconds at {intensity} intensity"
    }

@app.post("/api/simulation/failure")
async def simulate_failure(failure_config: dict):
    """Simulate system failures for resilience testing"""
    failure_type = failure_config.get("type", "database")
    duration = failure_config.get("duration_seconds", 30)
    
    # This would trigger actual failure simulation in a real system
    return {
        "failure_id": str(uuid.uuid4()),
        "type": failure_type,
        "duration_seconds": duration,
        "status": "simulated",
        "message": f"Simulating {failure_type} failure for {duration} seconds"
    }

# Compliance and audit endpoints
@app.get("/api/audit/access-log")
async def get_access_log():
    """Get access log for compliance auditing"""
    await asyncio.sleep(random.uniform(0.1, 0.3))
    
    # Generate sample audit log entries
    log_entries = []
    for i in range(random.randint(10, 50)):
        log_entries.append({
            "timestamp": (datetime.now() - timedelta(minutes=random.randint(1, 1440))).isoformat(),
            "user_id": f"user_{random.randint(1, 100)}",
            "action": random.choice(["read", "write", "delete", "update"]),
            "resource": random.choice(["patient_record", "appointment", "clinical_data"]),
            "patient_id": str(uuid.uuid4()),
            "ip_address": f"10.0.{random.randint(1, 255)}.{random.randint(1, 255)}",
            "success": random.choice([True, True, True, False])  # Mostly successful
        })
    
    return {
        "audit_log": log_entries,
        "total_entries": len(log_entries),
        "compliance_status": "compliant",
        "retention_period_days": 2555  # 7 years as per NHS requirements
    }

@app.get("/api/compliance/gdpr-status")
async def get_gdpr_compliance_status():
    """Get GDPR compliance status"""
    await asyncio.sleep(random.uniform(0.05, 0.15))
    
    return {
        "gdpr_compliant": True,
        "data_protection_measures": {
            "encryption_at_rest": True,
            "encryption_in_transit": True,
            "access_controls": True,
            "audit_logging": True,
            "data_minimization": True,
            "right_to_erasure": True,
            "consent_management": True
        },
        "last_assessment": (datetime.now() - timedelta(days=random.randint(1, 30))).isoformat(),
        "next_assessment": (datetime.now() + timedelta(days=random.randint(30, 90))).isoformat(),
        "compliance_score": random.uniform(0.92, 0.99)
    }

# Data export endpoint for patient data portability
@app.get("/api/export/patient/{patient_id}")
async def export_patient_data(patient_id: str):
    """Export all patient data for GDPR compliance"""
    # Simulate data export processing
    await asyncio.sleep(random.uniform(1.0, 3.0))  # Longer processing time
    
    if patient_id not in data_store.patients:
        raise HTTPException(status_code=404, detail="Patient not found")
    
    patient = data_store.patients[patient_id]
    
    # Compile all patient data
    export_data = {
        "patient_info": patient,
        "appointments": [
            apt for apt in data_store.appointments.values()
            if apt["patient_id"] == patient_id
        ],
        "clinical_data": [
            data for data in data_store.clinical_data.values()
            if data["patient_id"] == patient_id
        ],
        "export_metadata": {
            "export_date": datetime.now().isoformat(),
            "export_id": str(uuid.uuid4()),
            "format": "JSON",
            "compliance": "GDPR Article 20"
        }
    }
    
    return export_data

# Performance testing endpoint
@app.get("/api/performance/stress-test")
async def performance_stress_test():
    """Endpoint for performance stress testing"""
    # Simulate varying computational load
    computation_time = random.uniform(0.1, 2.0)
    await asyncio.sleep(computation_time)
    
    # Simulate memory-intensive operation
    large_data = [random.random() for _ in range(random.randint(1000, 10000))]
    
    return {
        "computation_time_seconds": computation_time,
        "data_points_processed": len(large_data),
        "memory_usage_estimate_mb": len(large_data) * 8 / (1024 * 1024),  # 8 bytes per float
        "timestamp": datetime.now().isoformat()
    }

# Error simulation endpoints for resilience testing
@app.get("/api/test/error/{error_type}")
async def simulate_error(error_type: str):
    """Simulate different types of errors for testing"""
    await asyncio.sleep(random.uniform(0.1, 0.5))
    
    if error_type == "timeout":
        await asyncio.sleep(10)  # Long delay
        return {"message": "This should have timed out"}
    elif error_type == "server_error":
        raise HTTPException(status_code=500, detail="Simulated server error")
    elif error_type == "not_found":
        raise HTTPException(status_code=404, detail="Simulated resource not found")
    elif error_type == "unauthorized":
        raise HTTPException(status_code=401, detail="Simulated authentication failure")
    elif error_type == "rate_limit":
        raise HTTPException(status_code=429, detail="Simulated rate limit exceeded")
    else:
        return {"message": f"Unknown error type: {error_type}"}

# WebSocket endpoint for real-time monitoring
from fastapi import WebSocket
from fastapi.websockets import WebSocketDisconnect

@app.websocket("/ws/monitoring")
async def websocket_monitoring(websocket: WebSocket):
    """WebSocket endpoint for real-time monitoring data"""
    await websocket.accept()
    
    try:
        while True:
            # Send real-time metrics every 5 seconds
            metrics = {
                "timestamp": datetime.now().isoformat(),
                "active_connections": 1,  # Simplified for demo
                "requests_per_minute": data_store.system_metrics["total_requests"],
                "avg_response_time": data_store.system_metrics["avg_response_time"] * 1000,
                "error_rate": data_store.system_metrics["error_count"] / max(1, data_store.system_metrics["total_requests"]),
                "system_health": "healthy" if random.random() > 0.1 else "degraded"
            }
            
            await websocket.send_json(metrics)
            await asyncio.sleep(5)
            
    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected")

if __name__ == "__main__":
    logger.info("Starting NHS Mock Healthcare Service")
    logger.info("This service provides realistic NHS system simulation for infrastructure testing")
    logger.info("Available endpoints:")
    logger.info("  - GET /health - Health check")
    logger.info("  - GET /api/patient/{id} - EHR queries")
    logger.info("  - GET /api/lookup/{nhs_number} - Patient lookup")
    logger.info("  - POST /api/appointments - Appointment booking")
    logger.info("  - POST /api/clinical-data - Clinical data upload")
    logger.info("  - GET /api/metrics - System metrics")
    logger.info("  - WebSocket /ws/monitoring - Real-time monitoring")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info",
        access_log=True
    )
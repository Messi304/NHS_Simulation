#!/usr/bin/env python3
"""
NHS Infrastructure Simulation Deployment Runner
===============================================

This script orchestrates the complete deployment and testing of the NHS
healthcare infrastructure automation research project. It coordinates
the Terraform infrastructure, mock service deployment, and comprehensive
simulation testing to meet all research objectives.

Author: Joseph Agboola
Project: NHS Healthcare Infrastructure Automation Research
University: Edge Hill University
"""

import os
import sys
import subprocess
import asyncio
import json
import time
import logging
import signal
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
import psutil
import requests
from concurrent.futures import ThreadPoolExecutor
import threading

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'nhs_deployment_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class NHSDeploymentRunner:
    """Main deployment orchestrator for NHS infrastructure simulation"""
    
    def __init__(self):
        self.terraform_dir = Path("terraform")
        self.simulation_results = {}
        self.mock_service_process = None
        self.deployment_start_time = None
        self.infrastructure_endpoints = {}
        
    def print_banner(self):
        """Print project banner"""
        banner = """
╔══════════════════════════════════════════════════════════════════════════════╗
║                NHS Healthcare Infrastructure Automation Research             ║
║                                                                              ║
║  Project: Designing and Automating Cloud Infrastructure with IaC and DevOps ║
║           for Scalable and Secure Patient Data Management                   ║
║                                                                              ║
║  Author: Joseph Agboola (26278995)                                          ║
║  University: Edge Hill University                                           ║
║  Module: CIS 4517 - Research and Development Project                        ║
║                                                                              ║
║  Research Objectives:                                                        ║
║  1. Comprehensive literature review and gap analysis                        ║
║  2. UK GDPR and NHS IG compliance automation (95% target)                   ║
║  3. 99.99% availability and <500ms response time validation                 ║
║  4. Deployment strategy comparison (blue-green, rolling, canary)            ║
║  5. Scalability testing (100 to 10,000+ concurrent users)                   ║
║                                                                              ║
╚══════════════════════════════════════════════════════════════════════════════╝
        """
        print(banner)
        logger.info("NHS Healthcare Infrastructure Automation Research Started")
    
    def check_prerequisites(self) -> bool:
        """Check all prerequisites are installed and configured"""
        logger.info("Checking prerequisites...")
        
        prerequisites = {
            "terraform": ["terraform", "--version"],
            "azure_cli": ["az", "--version"],
            "python": [sys.executable, "--version"],
            "docker": ["docker", "--version"]
        }
        
        missing = []
        for tool, cmd in prerequisites.items():
            try:
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
                if result.returncode == 0:
                    logger.info(f"✓ {tool} is available")
                else:
                    logger.error(f"✗ {tool} check failed")
                    missing.append(tool)
            except (subprocess.TimeoutExpired, FileNotFoundError):
                logger.error(f"✗ {tool} not found")
                missing.append(tool)
        
        if missing:
            logger.error(f"Missing prerequisites: {', '.join(missing)}")
            logger.error("Please install missing tools before running the simulation")
            return False
        
        # Check Azure login status
        try:
            result = subprocess.run(["az", "account", "show"], capture_output=True, text=True)
            if result.returncode == 0:
                account_info = json.loads(result.stdout)
                logger.info(f"✓ Azure CLI authenticated as {account_info.get('user', {}).get('name', 'Unknown')}")
            else:
                logger.warning("Azure CLI not authenticated. Please run 'az login'")
                return False
        except Exception as e:
            logger.error(f"Azure authentication check failed: {e}")
            return False
        
        logger.info("All prerequisites satisfied")
        return True
    
    def validate_terraform_configuration(self) -> bool:
        """Validate Terraform configuration"""
        logger.info("Validating Terraform configuration...")
        
        if not self.terraform_dir.exists():
            logger.error(f"Terraform directory not found: {self.terraform_dir}")
            return False
        
        # Check for required Terraform files
        required_files = ["main.tf", "variables.tf", "outputs.tf"]
        missing_files = []
        
        for file in required_files:
            if not (self.terraform_dir / file).exists():
                missing_files.append(file)
        
        if missing_files:
            logger.warning(f"Missing Terraform files: {', '.join(missing_files)}")
            logger.info("Proceeding with available configuration...")
        
        # Validate Terraform syntax
        try:
            os.chdir(self.terraform_dir)
            result = subprocess.run(["terraform", "validate"], capture_output=True, text=True)
            if result.returncode == 0:
                logger.info("✓ Terraform configuration is valid")
                return True
            else:
                logger.error(f"Terraform validation failed: {result.stderr}")
                return False
        except Exception as e:
            logger.error(f"Terraform validation error: {e}")
            return False
        finally:
            os.chdir("..")
    
    def deploy_terraform_infrastructure(self) -> bool:
        """Deploy infrastructure using Terraform"""
        logger.info("Deploying Terraform infrastructure...")
        
        try:
            os.chdir(self.terraform_dir)
            
            # Initialize Terraform
            logger.info("Initializing Terraform...")
            result = subprocess.run(["terraform", "init"], capture_output=True, text=True)
            if result.returncode != 0:
                logger.error(f"Terraform init failed: {result.stderr}")
                return False
            
            # Plan deployment
            logger.info("Planning Terraform deployment...")
            result = subprocess.run(["terraform", "plan", "-out=tfplan"], capture_output=True, text=True)
            if result.returncode != 0:
                logger.error(f"Terraform plan failed: {result.stderr}")
                return False
            
            logger.info("Terraform plan completed successfully")
            
            # Apply deployment (with auto-approval for automation)
            logger.info("Applying Terraform configuration...")
            logger.warning("This will create real Azure resources and may incur costs")
            
            # In a real deployment, you might want to prompt for confirmation
            apply_result = subprocess.run(
                ["terraform", "apply", "-auto-approve", "tfplan"], 
                capture_output=True, 
                text=True,
                timeout=1800  # 30 minutes timeout
            )
            
            if apply_result.returncode == 0:
                logger.info("✓ Terraform infrastructure deployed successfully")
                
                # Extract outputs
                output_result = subprocess.run(
                    ["terraform", "output", "-json"], 
                    capture_output=True, 
                    text=True
                )
                
                if output_result.returncode == 0:
                    outputs = json.loads(output_result.stdout)
                    self.infrastructure_endpoints = self.extract_endpoints(outputs)
                    logger.info(f"Infrastructure endpoints extracted: {len(self.infrastructure_endpoints)} endpoints")
                
                return True
            else:
                logger.error(f"Terraform apply failed: {apply_result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            logger.error("Terraform deployment timed out (30 minutes)")
            return False
        except Exception as e:
            logger.error(f"Terraform deployment error: {e}")
            return False
        finally:
            os.chdir("..")
    
    def extract_endpoints(self, terraform_outputs: Dict) -> Dict:
        """Extract service endpoints from Terraform outputs"""
        endpoints = {}
        
        # Map Terraform outputs to service endpoints
        endpoint_mappings = {
            "web_app_urls": "web_applications",
            "sql_server_fqdn": "database_server",
            "key_vault_uri": "key_vault",
            "storage_account_primary_endpoint": "storage_account",
            "log_analytics_workspace_id": "monitoring"
        }
        
        for tf_output, service_name in endpoint_mappings.items():
            if tf_output in terraform_outputs:
                value = terraform_outputs[tf_output].get("value")
                if value:
                    endpoints[service_name] = value
                    logger.info(f"Extracted {service_name}: {value}")
        
        return endpoints
    
    def start_mock_service(self) -> bool:
        """Start the NHS mock healthcare service"""
        logger.info("Starting NHS mock healthcare service...")
        
        try:
            # Start the mock service in a subprocess
            self.mock_service_process = subprocess.Popen(
                [sys.executable, "nhs_mock_service.py"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # Wait for service to start up
            time.sleep(10)
            
            # Check if service is responding
            for attempt in range(5):
                try:
                    response = requests.get("http://localhost:8000/health", timeout=5)
                    if response.status_code == 200:
                        logger.info("✓ NHS mock service is running and responding")
                        return True
                except requests.RequestException:
                    logger.info(f"Waiting for mock service to start (attempt {attempt + 1}/5)...")
                    time.sleep(5)
            
            logger.error("Mock service failed to start or is not responding")
            return False
            
        except Exception as e:
            logger.error(f"Failed to start mock service: {e}")
            return False
    
    def run_comprehensive_simulation(self) -> Dict:
        """Run the comprehensive NHS infrastructure simulation"""
        logger.info("Starting comprehensive infrastructure simulation...")
        
        try:
            # Import and run the simulation framework
            from nhs_simulation_framework import SimulationOrchestrator
            
            # Determine the base URL for testing
            base_url = "http://localhost:8000"  # Mock service URL
            
            # If we have real infrastructure endpoints, we could use those instead
            if "web_applications" in self.infrastructure_endpoints:
                # Use real infrastructure endpoints if available
                logger.info("Using real infrastructure endpoints for testing")
                base_url = self.infrastructure_endpoints["web_applications"]
            
            # Create and run simulation
            orchestrator = SimulationOrchestrator(base_url)
            results = asyncio.run(orchestrator.run_comprehensive_simulation())
            
            # Save results with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            results_file = f"nhs_simulation_results_{timestamp}.json"
            orchestrator.save_results(results_file)
            
            logger.info(f"✓ Simulation completed successfully. Results saved to {results_file}")
            return results
            
        except Exception as e:
            logger.error(f"Simulation failed: {e}")
            return {}
    
    def generate_research_report(self, simulation_results: Dict) -> str:
        """Generate comprehensive research report"""
        logger.info("Generating comprehensive research report...")
        
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        report = f"""
# NHS Healthcare Infrastructure Automation Research Report

**Generated:** {timestamp}
**Author:** Joseph Agboola (26278995)
**Institution:** Edge Hill University
**Module:** CIS 4517 - Research and Development Project

## Executive Summary

This report presents the results of comprehensive testing and evaluation of automated 
cloud infrastructure for NHS healthcare systems, addressing the critical gap in 
empirical evidence for Infrastructure as Code (IaC) and DevOps implementations 
in UK healthcare contexts.

## Research Objectives Achievement

"""
        
        if "analysis_summary" in simulation_results:
            summary = simulation_results["analysis_summary"]
            
            if "research_objectives_status" in summary:
                report += "### Objective Achievement Status\n\n"
                for obj, status in summary["research_objectives_status"].items():
                    if isinstance(status, dict):
                        report += f"- **{obj}**: {status['status']}\n"
                        if 'compliance_score' in status:
                            report += f"  - Compliance Score: {status['compliance_score']:.2%}\n"
                        if 'performance_target_met' in status:
                            report += f"  - Performance Target: {'✓' if status['performance_target_met'] else '✗'}\n"
                        if 'availability_target_met' in status:
                            report += f"  - Availability Target: {'✓' if status['availability_target_met'] else '✗'}\n"
                    else:
                        report += f"- **{obj}**: {status}\n"
                report += "\n"
            
            # Performance Results
            if "performance_summary" in summary:
                report += "## Performance Evaluation Results\n\n"
                perf = summary["performance_summary"]
                
                if "baseline" in perf:
                    baseline = perf["baseline"]
                    report += f"### Baseline Performance\n"
                    report += f"- **EHR Average Response Time:** {baseline['ehr_avg_response_ms']:.2f}ms\n"
                    report += f"- **Target Compliance (<500ms):** {'✓ Achieved' if baseline['target_compliance'] else '✗ Not Met'}\n"
                    report += f"- **Overall Success Rate:** {baseline['overall_success_rate']:.2%}\n\n"
                
                if "availability" in perf:
                    avail = perf["availability"]
                    report += f"### Availability Monitoring\n"
                    report += f"- **Achieved Availability:** {avail['achieved_availability']:.4f}%\n"
                    report += f"- **Target Availability:** {avail['target_availability']:.4f}%\n"
                    report += f"- **SLA Compliance:** {'✓' if avail.get('sla_compliant', {}).get('availability_met') else '✗'}\n\n"
        
        # Compliance Results
        if "compliance_validation" in simulation_results:
            comp = simulation_results["compliance_validation"]
            report += "## Compliance Validation Results\n\n"
            report += f"- **Overall Compliance Score:** {comp.get('overall', 0):.2%}\n"
            report += f"- **UK GDPR Encryption:** {comp.get('uk_gdpr_encryption', 0):.2%}\n"
            report += f"- **NHS IG Access Control:** {comp.get('nhs_ig_access_control', 0):.2%}\n"
            report += f"- **Audit Trail Completeness:** {comp.get('audit_trail_completeness', 0):.2%}\n"
            report += f"- **Data Retention Policy:** {comp.get('data_retention_policy', 0):.2%}\n"
            report += f"- **Backup Procedures:** {comp.get('backup_procedures', 0):.2%}\n\n"
        
        # Scalability Results
        if "scalability_testing" in simulation_results:
            scalability = simulation_results["scalability_testing"]
            if scalability:
                report += "## Scalability Testing Results\n\n"
                max_users = max([test["concurrent_users"] for test in scalability])
                min_response = min([test["avg_response_time_ms"] for test in scalability])
                max_response = max([test["avg_response_time_ms"] for test in scalability])
                
                report += "- Maximum Concurrent Users: " + str(max_users) + "\n"
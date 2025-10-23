"""
Azure Data Factory Pipeline Analyzer
Main analyzer class for extracting and analyzing ADF pipeline information
"""

import os
import json
import logging
from typing import List, Dict, Any, Optional
from azure.identity import DefaultAzureCredential, ClientSecretCredential
from azure.mgmt.datafactory import DataFactoryManagementClient
from azure.mgmt.resource import ResourceManagementClient
from dotenv import load_dotenv
import pandas as pd

from .pipeline_parser import PipelineParser
from .hierarchy_builder import HierarchyBuilder
from .exporters import ExcelExporter, CSVExporter

class ADFAnalyzer:
    """
    Main analyzer class for Azure Data Factory pipelines
    Provides comprehensive analysis of pipeline hierarchies, activities, and connections
    """
    
    def __init__(self, subscription_id: Optional[str] = None, 
                 resource_group: Optional[str] = None,
                 factory_name: Optional[str] = None):
        """
        Initialize the ADF Analyzer
        
        Args:
            subscription_id: Azure subscription ID
            resource_group: Resource group name
            factory_name: Data Factory name
        """
        # Load environment variables
        load_dotenv()
        
        # Set up logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
        
        # Azure configuration
        self.subscription_id = subscription_id or os.getenv('AZURE_SUBSCRIPTION_ID')
        self.resource_group = resource_group or os.getenv('AZURE_RESOURCE_GROUP_NAME')
        self.factory_name = factory_name or os.getenv('AZURE_DATA_FACTORY_NAME')
        
        if not all([self.subscription_id, self.resource_group, self.factory_name]):
            raise ValueError("Missing required Azure configuration. Check environment variables or parameters.")
        
        # Initialize Azure clients
        self.credential = self._get_credential()
        self.adf_client = DataFactoryManagementClient(
            credential=self.credential,
            subscription_id=self.subscription_id
        )
        self.resource_client = ResourceManagementClient(
            credential=self.credential,
            subscription_id=self.subscription_id
        )
        
        # Initialize analysis components
        self.pipeline_parser = PipelineParser()
        self.hierarchy_builder = HierarchyBuilder()
        
        self.logger.info(f"Initialized ADF Analyzer for factory: {self.factory_name}")
    
    def _get_credential(self):
        """
        Get Azure credential using multiple authentication methods
        Priority: Service Principal (if provided) -> Azure CLI -> Managed Identity -> Interactive Browser
        """
        # Check for Service Principal credentials
        client_id = os.getenv('AZURE_CLIENT_ID')
        client_secret = os.getenv('AZURE_CLIENT_SECRET')
        tenant_id = os.getenv('AZURE_TENANT_ID')
        
        # Option 1: Service Principal Authentication (if all required values are provided)
        if client_id and client_secret and tenant_id:
            try:
                self.logger.info("🔑 Using Service Principal authentication")
                self.logger.info(f"   Client ID: {client_id[:8]}...")
                self.logger.info(f"   Tenant ID: {tenant_id[:8]}...")
                
                credential = ClientSecretCredential(
                    tenant_id=tenant_id,
                    client_id=client_id,
                    client_secret=client_secret
                )
                
                # Test the credential
                self._test_credential(credential)
                return credential
                
            except Exception as e:
                self.logger.warning(f"Service Principal authentication failed: {str(e)}")
                self.logger.info("Falling back to Azure CLI authentication...")
        
        # Option 2: Azure CLI / Managed Identity / Interactive Browser
        else:
            self.logger.info("🔑 Service Principal credentials not provided or incomplete")
            if client_id or client_secret:
                self.logger.warning("⚠️  Partial Service Principal credentials detected. Please provide all required values:")
                self.logger.warning("   - AZURE_CLIENT_ID")
                self.logger.warning("   - AZURE_CLIENT_SECRET") 
                self.logger.warning("   - AZURE_TENANT_ID")
        
        try:
            self.logger.info("🔑 Using Default Azure Credential (Azure CLI -> Managed Identity -> Interactive)")
            self.logger.info("   This will try in order:")
            self.logger.info("   1. Azure CLI (if logged in with 'az login')")
            self.logger.info("   2. Managed Identity (if running on Azure)")
            self.logger.info("   3. Interactive Browser (as fallback)")
            
            credential = DefaultAzureCredential()
            
            # Test the credential
            self._test_credential(credential)
            return credential
            
        except Exception as e:
            self.logger.error(f"❌ All authentication methods failed: {str(e)}")
            self.logger.error("Please try one of the following:")
            self.logger.error("1. Login via Azure CLI: az login")
            self.logger.error("2. Set Service Principal credentials in .env file")
            self.logger.error("3. Run on Azure with Managed Identity")
            raise
    
    def _test_credential(self, credential):
        """Test if the credential works by attempting to get a token"""
        try:
            # Test the credential by requesting a token
            token = credential.get_token("https://management.azure.com/.default")
            self.logger.info("✅ Authentication successful!")
        except Exception as e:
            self.logger.error(f"❌ Credential test failed: {str(e)}")
            raise
    
    def get_all_pipelines(self) -> List[Dict[str, Any]]:
        """
        Retrieve all pipelines from the Data Factory
        
        Returns:
            List of pipeline dictionaries with metadata and definitions
        """
        try:
            self.logger.info("Fetching all pipelines from Data Factory...")
            
            pipelines = []
            pipeline_list = self.adf_client.pipelines.list_by_factory(
                resource_group_name=self.resource_group,
                factory_name=self.factory_name
            )
            
            for pipeline in pipeline_list:
                try:
                    # Get detailed pipeline definition
                    pipeline_detail = self.adf_client.pipelines.get(
                        resource_group_name=self.resource_group,
                        factory_name=self.factory_name,
                        pipeline_name=pipeline.name
                    )
                    
                    pipeline_dict = {
                        'name': pipeline.name,
                        'type': pipeline.type,
                        'etag': pipeline.etag,
                        'properties': pipeline_detail.properties.__dict__ if pipeline_detail.properties else {},
                        'definition': pipeline_detail.__dict__
                    }
                    
                    pipelines.append(pipeline_dict)
                    self.logger.debug(f"Retrieved pipeline: {pipeline.name}")
                    
                except Exception as e:
                    self.logger.error(f"Error retrieving pipeline {pipeline.name}: {str(e)}")
                    continue
            
            self.logger.info(f"Successfully retrieved {len(pipelines)} pipelines")
            return pipelines
            
        except Exception as e:
            self.logger.error(f"Error fetching pipelines: {str(e)}")
            raise
    
    def get_linked_services(self) -> List[Dict[str, Any]]:
        """
        Retrieve all linked services from the Data Factory
        
        Returns:
            List of linked service dictionaries
        """
        try:
            self.logger.info("Fetching linked services...")
            
            linked_services = []
            service_list = self.adf_client.linked_services.list_by_factory(
                resource_group_name=self.resource_group,
                factory_name=self.factory_name
            )
            
            for service in service_list:
                try:
                    service_detail = self.adf_client.linked_services.get(
                        resource_group_name=self.resource_group,
                        factory_name=self.factory_name,
                        linked_service_name=service.name
                    )
                    
                    linked_services.append({
                        'name': service.name,
                        'type': service.type,
                        'properties': service_detail.properties.__dict__ if service_detail.properties else {}
                    })
                    
                except Exception as e:
                    self.logger.error(f"Error retrieving linked service {service.name}: {str(e)}")
                    continue
            
            self.logger.info(f"Retrieved {len(linked_services)} linked services")
            return linked_services
            
        except Exception as e:
            self.logger.error(f"Error fetching linked services: {str(e)}")
            raise
    
    def analyze_all_pipelines(self) -> Dict[str, Any]:
        """
        Perform comprehensive analysis of all pipelines
        
        Returns:
            Dictionary containing analysis results
        """
        self.logger.info("Starting comprehensive pipeline analysis...")
        
        try:
            # Get raw data
            pipelines = self.get_all_pipelines()
            linked_services = self.get_linked_services()
            
            # Parse pipeline activities and relationships
            parsed_pipelines = []
            for pipeline in pipelines:
                parsed = self.pipeline_parser.parse_pipeline(pipeline, linked_services)
                parsed_pipelines.append(parsed)
            
            # Build hierarchy relationships
            hierarchy_data = self.hierarchy_builder.build_hierarchy(parsed_pipelines)
            
            # Compile results
            results = {
                'summary': {
                    'total_pipelines': len(pipelines),
                    'total_linked_services': len(linked_services),
                    'analysis_timestamp': pd.Timestamp.now().isoformat()
                },
                'pipelines': parsed_pipelines,
                'hierarchy': hierarchy_data,
                'linked_services': linked_services
            }
            
            self.logger.info("Pipeline analysis completed successfully")
            return results
            
        except Exception as e:
            self.logger.error(f"Error during pipeline analysis: {str(e)}")
            raise
    
    def export_to_excel(self, analysis_results: Dict[str, Any], filename: str = "adf_analysis.xlsx"):
        """
        Export analysis results to Excel file
        
        Args:
            analysis_results: Results from analyze_all_pipelines()
            filename: Output filename
        """
        output_dir = os.getenv('OUTPUT_DIRECTORY', 'output')
        os.makedirs(output_dir, exist_ok=True)
        
        filepath = os.path.join(output_dir, filename)
        exporter = ExcelExporter()
        exporter.export(analysis_results, filepath)
        
        self.logger.info(f"Results exported to: {filepath}")
    
    def export_to_csv(self, analysis_results: Dict[str, Any], base_filename: str = "adf_analysis"):
        """
        Export analysis results to CSV files
        
        Args:
            analysis_results: Results from analyze_all_pipelines()
            base_filename: Base filename for CSV files
        """
        output_dir = os.getenv('OUTPUT_DIRECTORY', 'output')
        os.makedirs(output_dir, exist_ok=True)
        
        exporter = CSVExporter()
        exporter.export(analysis_results, output_dir, base_filename)
        
        self.logger.info(f"Results exported to CSV files in: {output_dir}")
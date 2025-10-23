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
    
    def get_triggers(self) -> List[Dict[str, Any]]:
        """
        Retrieve all triggers from the Data Factory
        
        Returns:
            List of trigger dictionaries with metadata and definitions
        """
        try:
            self.logger.info("Fetching triggers...")
            
            triggers = []
            trigger_list = self.adf_client.triggers.list_by_factory(
                resource_group_name=self.resource_group,
                factory_name=self.factory_name
            )
            
            for trigger in trigger_list:
                try:
                    # Get detailed trigger definition
                    trigger_detail = self.adf_client.triggers.get(
                        resource_group_name=self.resource_group,
                        factory_name=self.factory_name,
                        trigger_name=trigger.name
                    )
                    
                    trigger_dict = {
                        'name': trigger.name,
                        'type': trigger.type,
                        'etag': trigger.etag,
                        'properties': trigger_detail.properties.__dict__ if trigger_detail.properties else {},
                        'definition': trigger_detail.__dict__
                    }
                    
                    triggers.append(trigger_dict)
                    self.logger.debug(f"Retrieved trigger: {trigger.name}")
                    
                except Exception as e:
                    self.logger.error(f"Error retrieving trigger {trigger.name}: {str(e)}")
                    continue
            
            self.logger.info(f"Successfully retrieved {len(triggers)} triggers")
            return triggers
            
        except Exception as e:
            self.logger.error(f"Error fetching triggers: {str(e)}")
            raise
    
    def get_datasets(self) -> List[Dict[str, Any]]:
        """
        Retrieve all datasets from the Data Factory
        
        Returns:
            List of dataset dictionaries
        """
        try:
            self.logger.info("Fetching datasets...")
            
            datasets = []
            dataset_list = self.adf_client.datasets.list_by_factory(
                resource_group_name=self.resource_group,
                factory_name=self.factory_name
            )
            
            for dataset in dataset_list:
                try:
                    dataset_detail = self.adf_client.datasets.get(
                        resource_group_name=self.resource_group,
                        factory_name=self.factory_name,
                        dataset_name=dataset.name
                    )
                    
                    datasets.append({
                        'name': dataset.name,
                        'type': dataset.type,
                        'properties': dataset_detail.properties.__dict__ if dataset_detail.properties else {}
                    })
                    
                except Exception as e:
                    self.logger.error(f"Error retrieving dataset {dataset.name}: {str(e)}")
                    continue
            
            self.logger.info(f"Retrieved {len(datasets)} datasets")
            return datasets
            
        except Exception as e:
            self.logger.error(f"Error fetching datasets: {str(e)}")
            raise
    
    def get_global_parameters(self) -> Dict[str, Any]:
        """
        Retrieve global parameters from the Data Factory
        
        Returns:
            Dictionary of global parameters
        """
        try:
            self.logger.info("Fetching global parameters...")
            
            # Get Data Factory details which include global parameters
            factory_detail = self.adf_client.factories.get(
                resource_group_name=self.resource_group,
                factory_name=self.factory_name
            )
            
            global_params = {}
            if hasattr(factory_detail, 'global_parameters') and factory_detail.global_parameters:
                global_params = factory_detail.global_parameters
            
            self.logger.info(f"Retrieved {len(global_params)} global parameters")
            return global_params
            
        except Exception as e:
            self.logger.error(f"Error fetching global parameters: {str(e)}")
            return {}
    
    def get_pipeline_runs(self, days_back: int = 7) -> List[Dict[str, Any]]:
        """
        Retrieve pipeline run history from the Data Factory
        
        Args:
            days_back: Number of days to look back for runs (default: 7)
            
        Returns:
            List of pipeline run dictionaries with execution details
        """
        try:
            from datetime import datetime, timedelta
            
            self.logger.info(f"Fetching pipeline runs for last {days_back} days...")
            
            # Calculate time range
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(days=days_back)
            
            # Query pipeline runs
            runs = self.adf_client.pipeline_runs.query_by_factory(
                resource_group_name=self.resource_group,
                factory_name=self.factory_name,
                filter_parameters={
                    'lastUpdatedAfter': start_time.isoformat() + 'Z',
                    'lastUpdatedBefore': end_time.isoformat() + 'Z'
                }
            )
            
            pipeline_runs = []
            for run in runs.value:
                run_dict = {
                    'run_id': run.run_id,
                    'pipeline_name': run.pipeline_name,
                    'status': run.status,
                    'run_start': run.run_start.isoformat() if run.run_start else None,
                    'run_end': run.run_end.isoformat() if run.run_end else None,
                    'duration_in_ms': run.duration_in_ms,
                    'parameters': run.parameters if run.parameters else {},
                    'run_dimension': run.run_dimension if hasattr(run, 'run_dimension') else {},
                    'invoker': {
                        'id': run.invoker.id if run.invoker and hasattr(run.invoker, 'id') else None,
                        'name': run.invoker.name if run.invoker and hasattr(run.invoker, 'name') else None,
                        'invoker_type': run.invoker.invoker_type if run.invoker and hasattr(run.invoker, 'invoker_type') else None
                    } if run.invoker else {},
                    'run_group_id': run.run_group_id if hasattr(run, 'run_group_id') else None,
                    'is_latest': run.is_latest if hasattr(run, 'is_latest') else False,
                    'message': run.message if hasattr(run, 'message') else None
                }
                
                # Calculate duration in human readable format
                if run.run_start and run.run_end:
                    duration = run.run_end - run.run_start
                    run_dict['duration_formatted'] = str(duration)
                elif run.duration_in_ms:
                    duration_seconds = run.duration_in_ms / 1000
                    run_dict['duration_formatted'] = f"{duration_seconds:.2f} seconds"
                
                pipeline_runs.append(run_dict)
            
            self.logger.info(f"Retrieved {len(pipeline_runs)} pipeline runs")
            return pipeline_runs
            
        except Exception as e:
            self.logger.error(f"Error fetching pipeline runs: {str(e)}")
            return []
    
    def get_trigger_runs(self, days_back: int = 7) -> List[Dict[str, Any]]:
        """
        Retrieve trigger run history from the Data Factory
        
        Args:
            days_back: Number of days to look back for runs (default: 7)
            
        Returns:
            List of trigger run dictionaries
        """
        try:
            from datetime import datetime, timedelta
            
            self.logger.info(f"Fetching trigger runs for last {days_back} days...")
            
            # Calculate time range
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(days=days_back)
            
            # Query trigger runs
            runs = self.adf_client.trigger_runs.query_by_factory(
                resource_group_name=self.resource_group,
                factory_name=self.factory_name,
                filter_parameters={
                    'lastUpdatedAfter': start_time.isoformat() + 'Z',
                    'lastUpdatedBefore': end_time.isoformat() + 'Z'
                }
            )
            
            trigger_runs = []
            for run in runs.value:
                run_dict = {
                    'trigger_run_id': run.trigger_run_id,
                    'trigger_name': run.trigger_name,
                    'trigger_type': run.trigger_type,
                    'trigger_run_timestamp': run.trigger_run_timestamp.isoformat() if run.trigger_run_timestamp else None,
                    'status': run.status,
                    'message': run.message if hasattr(run, 'message') else None,
                    'properties': run.properties if hasattr(run, 'properties') else {},
                    'triggered_pipelines': run.triggered_pipelines if hasattr(run, 'triggered_pipelines') else []
                }
                
                trigger_runs.append(run_dict)
            
            self.logger.info(f"Retrieved {len(trigger_runs)} trigger runs")
            return trigger_runs
            
        except Exception as e:
            self.logger.error(f"Error fetching trigger runs: {str(e)}")
            return []
    
    def get_activity_runs(self, pipeline_run_id: str) -> List[Dict[str, Any]]:
        """
        Retrieve activity runs for a specific pipeline run
        
        Args:
            pipeline_run_id: The pipeline run ID to get activity runs for
            
        Returns:
            List of activity run dictionaries
        """
        try:
            from datetime import datetime, timedelta
            
            # Calculate time range (last 30 days to be safe)
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(days=30)
            
            runs = self.adf_client.activity_runs.query_by_pipeline_run(
                resource_group_name=self.resource_group,
                factory_name=self.factory_name,
                run_id=pipeline_run_id,
                filter_parameters={
                    'lastUpdatedAfter': start_time.isoformat() + 'Z',
                    'lastUpdatedBefore': end_time.isoformat() + 'Z'
                }
            )
            
            activity_runs = []
            for run in runs.value:
                run_dict = {
                    'activity_run_id': run.activity_run_id,
                    'pipeline_run_id': run.pipeline_run_id,
                    'activity_name': run.activity_name,
                    'activity_type': run.activity_type,
                    'pipeline_name': run.pipeline_name,
                    'status': run.status,
                    'activity_run_start': run.activity_run_start.isoformat() if run.activity_run_start else None,
                    'activity_run_end': run.activity_run_end.isoformat() if run.activity_run_end else None,
                    'duration_in_ms': run.duration_in_ms,
                    'input': run.input if hasattr(run, 'input') else {},
                    'output': run.output if hasattr(run, 'output') else {},
                    'error': run.error.__dict__ if hasattr(run, 'error') and run.error else {},
                    'linked_service_name': run.linked_service_name if hasattr(run, 'linked_service_name') else None
                }
                
                # Calculate duration in human readable format
                if run.activity_run_start and run.activity_run_end:
                    duration = run.activity_run_end - run.activity_run_start
                    run_dict['duration_formatted'] = str(duration)
                elif run.duration_in_ms:
                    duration_seconds = run.duration_in_ms / 1000
                    run_dict['duration_formatted'] = f"{duration_seconds:.2f} seconds"
                
                activity_runs.append(run_dict)
            
            return activity_runs
            
        except Exception as e:
            self.logger.error(f"Error fetching activity runs for pipeline {pipeline_run_id}: {str(e)}")
            return []
    
    def analyze_all_pipelines(self, include_monitoring: bool = True, monitoring_days: int = 7) -> Dict[str, Any]:
        """
        Perform comprehensive analysis of all ADF components
        
        Args:
            include_monitoring: Whether to include monitoring data (pipeline/trigger runs)
            monitoring_days: Number of days of monitoring data to retrieve
        
        Returns:
            Dictionary containing complete analysis results
        """
        self.logger.info("Starting comprehensive ADF analysis...")
        
        try:
            # Get all ADF components
            self.logger.info("Fetching ADF metadata...")
            pipelines = self.get_all_pipelines()
            linked_services = self.get_linked_services()
            triggers = self.get_triggers()
            datasets = self.get_datasets()
            global_parameters = self.get_global_parameters()
            
            # Parse pipeline activities and relationships
            self.logger.info("Parsing pipeline definitions...")
            parsed_pipelines = []
            for pipeline in pipelines:
                parsed = self.pipeline_parser.parse_pipeline(pipeline, linked_services)
                parsed_pipelines.append(parsed)
            
            # Build hierarchy relationships
            self.logger.info("Building hierarchy relationships...")
            hierarchy_data = self.hierarchy_builder.build_hierarchy(parsed_pipelines)
            
            # Get monitoring data if requested
            monitoring_data = {}
            if include_monitoring:
                self.logger.info(f"Fetching monitoring data for last {monitoring_days} days...")
                pipeline_runs = self.get_pipeline_runs(monitoring_days)
                trigger_runs = self.get_trigger_runs(monitoring_days)
                
                # Get activity runs for recent pipeline runs (limit to last 10 for performance)
                activity_runs_by_pipeline = {}
                recent_pipeline_runs = pipeline_runs[:10] if pipeline_runs else []
                
                for run in recent_pipeline_runs:
                    run_id = run.get('run_id')
                    if run_id:
                        activity_runs = self.get_activity_runs(run_id)
                        if activity_runs:
                            activity_runs_by_pipeline[run_id] = activity_runs
                
                monitoring_data = {
                    'pipeline_runs': pipeline_runs,
                    'trigger_runs': trigger_runs,
                    'activity_runs_by_pipeline': activity_runs_by_pipeline,
                    'monitoring_period_days': monitoring_days
                }
            
            # Compile comprehensive results
            results = {
                'summary': {
                    'total_pipelines': len(pipelines),
                    'total_linked_services': len(linked_services),
                    'total_triggers': len(triggers),
                    'total_datasets': len(datasets),
                    'total_global_parameters': len(global_parameters),
                    'analysis_timestamp': pd.Timestamp.now().isoformat(),
                    'monitoring_included': include_monitoring,
                    'monitoring_days': monitoring_days if include_monitoring else 0
                },
                'pipelines': parsed_pipelines,
                'hierarchy': hierarchy_data,
                'linked_services': linked_services,
                'triggers': triggers,
                'datasets': datasets,
                'global_parameters': global_parameters,
                'monitoring': monitoring_data
            }
            
            # Add monitoring summary statistics
            if include_monitoring:
                results['summary'].update({
                    'total_pipeline_runs': len(pipeline_runs),
                    'total_trigger_runs': len(trigger_runs),
                    'successful_pipeline_runs': len([r for r in pipeline_runs if r.get('status') == 'Succeeded']),
                    'failed_pipeline_runs': len([r for r in pipeline_runs if r.get('status') == 'Failed']),
                    'successful_trigger_runs': len([r for r in trigger_runs if r.get('status') == 'Succeeded']),
                    'failed_trigger_runs': len([r for r in trigger_runs if r.get('status') == 'Failed'])
                })
            
            self.logger.info("Comprehensive ADF analysis completed successfully")
            return results
            
        except Exception as e:
            self.logger.error(f"Error during ADF analysis: {str(e)}")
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
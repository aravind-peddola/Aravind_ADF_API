"""
Pipeline Parser Module
Handles parsing of Azure Data Factory pipeline JSON definitions
"""

import json
import logging
from typing import Dict, List, Any, Optional

class PipelineParser:
    """
    Parser for Azure Data Factory pipeline definitions
    Extracts activities, dependencies, and configuration details
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def parse_pipeline(self, pipeline_data: Dict[str, Any], 
                      linked_services: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Parse a single pipeline and extract detailed information
        
        Args:
            pipeline_data: Raw pipeline data from Azure API
            linked_services: List of available linked services
            
        Returns:
            Parsed pipeline information with activities and relationships
        """
        try:
            properties = pipeline_data.get('properties', {})
            activities = properties.get('activities', [])
            parameters = properties.get('parameters', {})
            variables = properties.get('variables', {})
            
            parsed_activities = []
            for activity in activities:
                parsed_activity = self._parse_activity(activity, linked_services)
                parsed_activities.append(parsed_activity)
            
            return {
                'pipeline_name': pipeline_data.get('name', ''),
                'pipeline_type': pipeline_data.get('type', ''),
                'description': properties.get('description', ''),
                'parameters': parameters,
                'variables': variables,
                'activities': parsed_activities,
                'activity_count': len(parsed_activities),
                'raw_definition': pipeline_data
            }
            
        except Exception as e:
            self.logger.error(f"Error parsing pipeline {pipeline_data.get('name', 'Unknown')}: {str(e)}")
            return {
                'pipeline_name': pipeline_data.get('name', 'Error'),
                'error': str(e),
                'activities': []
            }
    
    def _parse_activity(self, activity: Dict[str, Any], 
                       linked_services: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Parse individual activity within a pipeline
        
        Args:
            activity: Activity definition from pipeline JSON
            linked_services: Available linked services
            
        Returns:
            Parsed activity information
        """
        activity_name = activity.get('name', '')
        activity_type = activity.get('type', '')
        
        parsed_activity = {
            'activity_name': activity_name,
            'activity_type': activity_type,
            'description': activity.get('description', ''),
            'depends_on': self._extract_dependencies(activity),
            'user_properties': activity.get('userProperties', []),
        }
        
        # Parse based on activity type
        if activity_type == 'Copy':
            parsed_activity.update(self._parse_copy_activity(activity, linked_services))
        elif activity_type == 'ExecutePipeline':
            parsed_activity.update(self._parse_execute_pipeline_activity(activity))
        elif activity_type == 'DataFlow':
            parsed_activity.update(self._parse_dataflow_activity(activity, linked_services))
        elif activity_type == 'Lookup':
            parsed_activity.update(self._parse_lookup_activity(activity, linked_services))
        elif activity_type == 'ForEach':
            parsed_activity.update(self._parse_foreach_activity(activity))
        elif activity_type == 'If':
            parsed_activity.update(self._parse_if_activity(activity))
        elif activity_type == 'Wait':
            parsed_activity.update(self._parse_wait_activity(activity))
        elif activity_type == 'WebActivity':
            parsed_activity.update(self._parse_web_activity(activity, linked_services))
        else:
            # Generic activity parsing
            parsed_activity.update(self._parse_generic_activity(activity))
        
        return parsed_activity
    
    def _extract_dependencies(self, activity: Dict[str, Any]) -> List[Dict[str, str]]:
        """Extract activity dependencies"""
        depends_on = activity.get('dependsOn', [])
        dependencies = []
        
        for dep in depends_on:
            if isinstance(dep, dict):
                dependencies.append({
                    'activity': dep.get('activity', ''),
                    'dependency_conditions': dep.get('dependencyConditions', [])
                })
        
        return dependencies
    
    def _parse_copy_activity(self, activity: Dict[str, Any], 
                           linked_services: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Parse Copy activity specifics"""
        type_properties = activity.get('typeProperties', {})
        source = type_properties.get('source', {})
        sink = type_properties.get('sink', {})
        
        # Extract source information
        source_info = {
            'source_type': source.get('type', ''),
            'source_dataset': self._get_dataset_info(activity.get('inputs', [{}])[0] if activity.get('inputs') else {}),
            'source_linked_service': self._find_linked_service_for_dataset(
                activity.get('inputs', [{}])[0] if activity.get('inputs') else {}, linked_services
            )
        }
        
        # Extract sink information
        sink_info = {
            'sink_type': sink.get('type', ''),
            'sink_dataset': self._get_dataset_info(activity.get('outputs', [{}])[0] if activity.get('outputs') else {}),
            'sink_linked_service': self._find_linked_service_for_dataset(
                activity.get('outputs', [{}])[0] if activity.get('outputs') else {}, linked_services
            )
        }
        
        # Extract transformation information
        transformations = []
        translator = type_properties.get('translator', {})
        if translator:
            transformations.append({
                'type': 'column_mapping',
                'details': translator
            })
        
        return {
            'source_details': source_info,
            'sink_details': sink_info,
            'transformations': transformations,
            'enable_staging': type_properties.get('enableStaging', False),
            'data_integration_units': type_properties.get('dataIntegrationUnits'),
            'parallel_copies': type_properties.get('parallelCopies')
        }
    
    def _parse_execute_pipeline_activity(self, activity: Dict[str, Any]) -> Dict[str, Any]:
        """Parse Execute Pipeline activity"""
        type_properties = activity.get('typeProperties', {})
        
        return {
            'target_pipeline': {
                'reference_name': type_properties.get('pipeline', {}).get('referenceName', ''),
                'type': type_properties.get('pipeline', {}).get('type', '')
            },
            'parameters': type_properties.get('parameters', {}),
            'wait_on_completion': type_properties.get('waitOnCompletion', True)
        }
    
    def _parse_dataflow_activity(self, activity: Dict[str, Any], 
                               linked_services: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Parse Data Flow activity"""
        type_properties = activity.get('typeProperties', {})
        
        return {
            'dataflow_reference': type_properties.get('dataflow', {}).get('referenceName', ''),
            'compute_type': type_properties.get('compute', {}).get('computeType', ''),
            'core_count': type_properties.get('compute', {}).get('coreCount'),
            'staging_info': type_properties.get('staging', {})
        }
    
    def _parse_lookup_activity(self, activity: Dict[str, Any], 
                             linked_services: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Parse Lookup activity"""
        type_properties = activity.get('typeProperties', {})
        source = type_properties.get('source', {})
        
        return {
            'source_type': source.get('type', ''),
            'query': source.get('query', ''),
            'dataset': self._get_dataset_info(type_properties.get('dataset', {})),
            'first_row_only': type_properties.get('firstRowOnly', True)
        }
    
    def _parse_foreach_activity(self, activity: Dict[str, Any]) -> Dict[str, Any]:
        """Parse ForEach activity"""
        type_properties = activity.get('typeProperties', {})
        
        return {
            'items_expression': type_properties.get('items', {}).get('value', ''),
            'is_sequential': type_properties.get('isSequential', True),
            'batch_count': type_properties.get('batchCount', 1),
            'nested_activities': [
                self._parse_activity(nested_activity, []) 
                for nested_activity in type_properties.get('activities', [])
            ]
        }
    
    def _parse_if_activity(self, activity: Dict[str, Any]) -> Dict[str, Any]:
        """Parse If Condition activity"""
        type_properties = activity.get('typeProperties', {})
        
        return {
            'expression': type_properties.get('expression', {}).get('value', ''),
            'if_true_activities': [
                self._parse_activity(nested_activity, []) 
                for nested_activity in type_properties.get('ifTrueActivities', [])
            ],
            'if_false_activities': [
                self._parse_activity(nested_activity, []) 
                for nested_activity in type_properties.get('ifFalseActivities', [])
            ]
        }
    
    def _parse_wait_activity(self, activity: Dict[str, Any]) -> Dict[str, Any]:
        """Parse Wait activity"""
        type_properties = activity.get('typeProperties', {})
        
        return {
            'wait_time_in_seconds': type_properties.get('waitTimeInSeconds', 0)
        }
    
    def _parse_web_activity(self, activity: Dict[str, Any], 
                          linked_services: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Parse Web activity"""
        type_properties = activity.get('typeProperties', {})
        
        return {
            'url': type_properties.get('url', ''),
            'method': type_properties.get('method', 'GET'),
            'headers': type_properties.get('headers', {}),
            'body': type_properties.get('body', ''),
            'authentication': type_properties.get('authentication', {}),
            'linked_service_name': type_properties.get('linkedServiceName', {}).get('referenceName', '')
        }
    
    def _parse_generic_activity(self, activity: Dict[str, Any]) -> Dict[str, Any]:
        """Parse generic activity properties"""
        type_properties = activity.get('typeProperties', {})
        
        return {
            'type_properties': type_properties,
            'policy': activity.get('policy', {}),
            'inputs': activity.get('inputs', []),
            'outputs': activity.get('outputs', [])
        }
    
    def _get_dataset_info(self, dataset_ref: Dict[str, Any]) -> Dict[str, str]:
        """Extract dataset information from reference"""
        return {
            'reference_name': dataset_ref.get('referenceName', ''),
            'type': dataset_ref.get('type', ''),
            'parameters': dataset_ref.get('parameters', {})
        }
    
    def _find_linked_service_for_dataset(self, dataset_ref: Dict[str, Any], 
                                       linked_services: List[Dict[str, Any]]) -> Dict[str, str]:
        """Find linked service associated with a dataset"""
        # This would require dataset definitions to resolve linked services
        # For now, return placeholder information
        return {
            'name': 'Unknown',
            'type': 'Unknown'
        }
"""
Export utilities for ADF analysis results
Supports Excel and CSV export formats
"""

import os
import logging
import pandas as pd
from typing import Dict, List, Any
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows

class ExcelExporter:
    """
    Export analysis results to Excel with multiple sheets and formatting
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def export(self, analysis_results: Dict[str, Any], filepath: str):
        """
        Export analysis results to Excel file with multiple sheets
        
        Args:
            analysis_results: Complete analysis results
            filepath: Output Excel file path
        """
        try:
            wb = Workbook()
            
            # Remove default sheet
            if 'Sheet' in wb.sheetnames:
                wb.remove(wb['Sheet'])
            
            # Create summary sheet
            self._create_summary_sheet(wb, analysis_results)
            
            # Create pipeline overview sheet
            self._create_pipeline_overview_sheet(wb, analysis_results)
            
            # Create hierarchy sheet
            self._create_hierarchy_sheet(wb, analysis_results)
            
            # Create activities sheet
            self._create_activities_sheet(wb, analysis_results)
            
            # Create data flow sheet
            self._create_data_flow_sheet(wb, analysis_results)
            
            # Create linked services sheet
            self._create_linked_services_sheet(wb, analysis_results)
            
            # Create triggers sheet
            self._create_triggers_sheet(wb, analysis_results)
            
            # Create datasets sheet
            self._create_datasets_sheet(wb, analysis_results)
            
            # Create global parameters sheet
            self._create_global_parameters_sheet(wb, analysis_results)
            
            # Create monitoring sheets if data is available
            if analysis_results.get('monitoring', {}).get('pipeline_runs'):
                self._create_pipeline_runs_sheet(wb, analysis_results)
                self._create_trigger_runs_sheet(wb, analysis_results)
            
            # Save workbook
            wb.save(filepath)
            self.logger.info(f"Excel export completed: {filepath}")
            
        except Exception as e:
            self.logger.error(f"Error exporting to Excel: {str(e)}")
            raise
    
    def _create_summary_sheet(self, wb: Workbook, results: Dict[str, Any]):
        """Create summary overview sheet"""
        ws = wb.create_sheet("Summary", 0)
        
        summary = results.get('summary', {})
        hierarchy = results.get('hierarchy', {})
        stats = hierarchy.get('summary_stats', {})
        
        # Summary data
        summary_data = [
            ["Analysis Summary", ""],
            ["Analysis Date", summary.get('analysis_timestamp', '')],
            ["", ""],
            ["Pipeline Statistics", ""],
            ["Total Pipelines", summary.get('total_pipelines', 0)],
            ["Parent Pipelines", stats.get('parent_pipelines', 0)],
            ["Total Activities", stats.get('total_activities', 0)],
            ["Average Activities per Pipeline", f"{stats.get('average_activities_per_pipeline', 0):.1f}"],
            ["", ""],
            ["Activity Type Distribution", "Count"],
        ]
        
        # Add activity types
        activity_types = stats.get('activity_type_distribution', {})
        for activity_type, count in sorted(activity_types.items()):
            summary_data.append([activity_type, count])
        
        # Write data
        for row_idx, (key, value) in enumerate(summary_data, 1):
            ws.cell(row=row_idx, column=1, value=key)
            ws.cell(row=row_idx, column=2, value=value)
        
        # Format headers
        self._format_sheet_headers(ws, summary_data)
    
    def _create_pipeline_overview_sheet(self, wb: Workbook, results: Dict[str, Any]):
        """Create pipeline overview sheet"""
        ws = wb.create_sheet("Pipeline Overview")
        
        pipelines = results.get('pipelines', [])
        
        # Column headers
        headers = [
            'Pipeline Name', 'Description', 'Activity Count', 'Activity Types',
            'Parameters', 'Variables', 'Has Child Pipelines'
        ]
        
        # Write headers
        for col_idx, header in enumerate(headers, 1):
            ws.cell(row=1, column=col_idx, value=header)
        
        # Write pipeline data
        hierarchy_data = results.get('hierarchy', {})
        pipeline_graph = hierarchy_data.get('pipeline_relationships', {})
        
        for row_idx, pipeline in enumerate(pipelines, 2):
            pipeline_name = pipeline.get('pipeline_name', '')
            activities = pipeline.get('activities', [])
            activity_types = list(set(activity.get('activity_type', '') for activity in activities))
            
            ws.cell(row=row_idx, column=1, value=pipeline_name)
            ws.cell(row=row_idx, column=2, value=pipeline.get('description', ''))
            ws.cell(row=row_idx, column=3, value=len(activities))
            ws.cell(row=row_idx, column=4, value=', '.join(activity_types))
            ws.cell(row=row_idx, column=5, value=len(pipeline.get('parameters', {})))
            ws.cell(row=row_idx, column=6, value=len(pipeline.get('variables', {})))
            ws.cell(row=row_idx, column=7, value='Yes' if pipeline_graph.get(pipeline_name, []) else 'No')
        
        self._format_sheet_headers(ws, [headers])
    
    def _create_hierarchy_sheet(self, wb: Workbook, results: Dict[str, Any]):
        """Create pipeline hierarchy sheet"""
        ws = wb.create_sheet("Pipeline Hierarchy")
        
        hierarchy_paths = results.get('hierarchy', {}).get('hierarchy_paths', [])
        
        # Headers
        headers = ['Hierarchy Path', 'Depth Level', 'Root Pipeline', 'Leaf Pipeline']
        
        for col_idx, header in enumerate(headers, 1):
            ws.cell(row=1, column=col_idx, value=header)
        
        # Write hierarchy paths
        for row_idx, path in enumerate(hierarchy_paths, 2):
            parts = path.split('->')
            depth = len(parts)
            root_pipeline = parts[0] if parts else ''
            leaf_pipeline = parts[-1] if parts else ''
            
            ws.cell(row=row_idx, column=1, value=path)
            ws.cell(row=row_idx, column=2, value=depth)
            ws.cell(row=row_idx, column=3, value=root_pipeline)
            ws.cell(row=row_idx, column=4, value=leaf_pipeline)
        
        self._format_sheet_headers(ws, [headers])
    
    def _create_activities_sheet(self, wb: Workbook, results: Dict[str, Any]):
        """Create detailed activities sheet"""
        ws = wb.create_sheet("Activities Detail")
        
        # Headers
        headers = [
            'Pipeline Name', 'Activity Name', 'Activity Type', 'Description',
            'Dependencies', 'Source Type', 'Source Dataset', 'Source Linked Service',
            'Sink Type', 'Sink Dataset', 'Sink Linked Service', 'Transformations'
        ]
        
        for col_idx, header in enumerate(headers, 1):
            ws.cell(row=1, column=col_idx, value=header)
        
        # Write activity data
        row_idx = 2
        pipelines = results.get('pipelines', [])
        
        for pipeline in pipelines:
            pipeline_name = pipeline.get('pipeline_name', '')
            activities = pipeline.get('activities', [])
            
            for activity in activities:
                # Basic activity info
                ws.cell(row=row_idx, column=1, value=pipeline_name)
                ws.cell(row=row_idx, column=2, value=activity.get('activity_name', ''))
                ws.cell(row=row_idx, column=3, value=activity.get('activity_type', ''))
                ws.cell(row=row_idx, column=4, value=activity.get('description', ''))
                
                # Dependencies
                deps = activity.get('depends_on', [])
                dep_names = [dep.get('activity', '') for dep in deps]
                ws.cell(row=row_idx, column=5, value=', '.join(dep_names))
                
                # Source/Sink info (for Copy activities)
                if activity.get('activity_type') == 'Copy':
                    source_details = activity.get('source_details', {})
                    sink_details = activity.get('sink_details', {})
                    
                    ws.cell(row=row_idx, column=6, value=source_details.get('source_type', ''))
                    ws.cell(row=row_idx, column=7, value=source_details.get('source_dataset', {}).get('reference_name', ''))
                    ws.cell(row=row_idx, column=8, value=source_details.get('source_linked_service', {}).get('name', ''))
                    
                    ws.cell(row=row_idx, column=9, value=sink_details.get('sink_type', ''))
                    ws.cell(row=row_idx, column=10, value=sink_details.get('sink_dataset', {}).get('reference_name', ''))
                    ws.cell(row=row_idx, column=11, value=sink_details.get('sink_linked_service', {}).get('name', ''))
                    
                    transformations = activity.get('transformations', [])
                    transform_info = ', '.join([t.get('type', '') for t in transformations])
                    ws.cell(row=row_idx, column=12, value=transform_info)
                
                row_idx += 1
        
        self._format_sheet_headers(ws, [headers])
    
    def _create_data_flow_sheet(self, wb: Workbook, results: Dict[str, Any]):
        """Create data flow analysis sheet"""
        ws = wb.create_sheet("Data Flow Analysis")
        
        # Headers
        headers = [
            'Pipeline Name', 'Flow Type', 'Activity Name', 'Dataset/Service Name',
            'Data Type', 'Linked Service', 'Transformation Details'
        ]
        
        for col_idx, header in enumerate(headers, 1):
            ws.cell(row=1, column=col_idx, value=header)
        
        # Write data flow information
        row_idx = 2
        execution_flows = results.get('hierarchy', {}).get('execution_flows', {})
        
        for pipeline_name, flow_info in execution_flows.items():
            # Data sources
            for source in flow_info.get('data_sources', []):
                ws.cell(row=row_idx, column=1, value=pipeline_name)
                ws.cell(row=row_idx, column=2, value='Source')
                ws.cell(row=row_idx, column=3, value=source.get('activity', ''))
                ws.cell(row=row_idx, column=4, value=source.get('dataset', ''))
                ws.cell(row=row_idx, column=5, value=source.get('type', ''))
                ws.cell(row=row_idx, column=6, value=source.get('linked_service', ''))
                row_idx += 1
            
            # Data sinks
            for sink in flow_info.get('data_sinks', []):
                ws.cell(row=row_idx, column=1, value=pipeline_name)
                ws.cell(row=row_idx, column=2, value='Sink')
                ws.cell(row=row_idx, column=3, value=sink.get('activity', ''))
                ws.cell(row=row_idx, column=4, value=sink.get('dataset', ''))
                ws.cell(row=row_idx, column=5, value=sink.get('type', ''))
                ws.cell(row=row_idx, column=6, value=sink.get('linked_service', ''))
                row_idx += 1
            
            # Transformations
            for transform in flow_info.get('transformations', []):
                ws.cell(row=row_idx, column=1, value=pipeline_name)
                ws.cell(row=row_idx, column=2, value='Transformation')
                ws.cell(row=row_idx, column=3, value=transform.get('activity', ''))
                ws.cell(row=row_idx, column=4, value=transform.get('dataflow_name', ''))
                ws.cell(row=row_idx, column=5, value=transform.get('transformation_type', ''))
                ws.cell(row=row_idx, column=6, value='')
                ws.cell(row=row_idx, column=7, value=str(transform.get('details', '')))
                row_idx += 1
        
        self._format_sheet_headers(ws, [headers])
    
    def _create_linked_services_sheet(self, wb: Workbook, results: Dict[str, Any]):
        """Create linked services sheet"""
        ws = wb.create_sheet("Linked Services")
        
        linked_services = results.get('linked_services', [])
        
        # Headers
        headers = ['Service Name', 'Service Type', 'Properties']
        
        for col_idx, header in enumerate(headers, 1):
            ws.cell(row=1, column=col_idx, value=header)
        
        # Write linked services data
        for row_idx, service in enumerate(linked_services, 2):
            ws.cell(row=row_idx, column=1, value=service.get('name', ''))
            ws.cell(row=row_idx, column=2, value=service.get('type', ''))
            
            # Properties summary
            props = service.get('properties', {})
            props_summary = f"Type: {props.get('type', 'Unknown')}"
            ws.cell(row=row_idx, column=3, value=props_summary)
        
        self._format_sheet_headers(ws, [headers])
    
    def _format_sheet_headers(self, ws, data):
        """Apply formatting to sheet headers"""
        # Header formatting
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        
        # Apply to first row
        for col in range(1, ws.max_column + 1):
            cell = ws.cell(row=1, column=col)
            cell.font = header_font
            cell.fill = header_fill
        
        # Auto-adjust column widths
        for col in ws.columns:
            max_length = 0
            column = col[0].column_letter
            for cell in col:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column].width = adjusted_width
    
    def _create_triggers_sheet(self, wb: Workbook, results: Dict[str, Any]):
        """Create triggers sheet"""
        ws = wb.create_sheet("Triggers")
        
        triggers = results.get('triggers', [])
        
        # Headers
        headers = ['Trigger Name', 'Trigger Type', 'Status', 'Description', 'Schedule/Event', 'Associated Pipelines']
        
        for col_idx, header in enumerate(headers, 1):
            ws.cell(row=1, column=col_idx, value=header)
        
        # Write triggers data
        for row_idx, trigger in enumerate(triggers, 2):
            properties = trigger.get('properties', {})
            
            ws.cell(row=row_idx, column=1, value=trigger.get('name', ''))
            ws.cell(row=row_idx, column=2, value=trigger.get('type', ''))
            
            # Status (runtime state)
            runtime_state = properties.get('runtimeState', 'Unknown')
            ws.cell(row=row_idx, column=3, value=runtime_state)
            
            # Description
            description = properties.get('description', '')
            ws.cell(row=row_idx, column=4, value=description)
            
            # Schedule or event info
            schedule_info = ""
            if 'recurrence' in properties:
                recurrence = properties.get('recurrence', {})
                frequency = recurrence.get('frequency', '')
                interval = recurrence.get('interval', '')
                schedule_info = f"{frequency} (every {interval})"
            elif 'events' in properties:
                events = properties.get('events', [])
                schedule_info = f"Event-based ({len(events)} events)"
            
            ws.cell(row=row_idx, column=5, value=schedule_info)
            
            # Associated pipelines
            pipelines = properties.get('pipelines', [])
            pipeline_names = [p.get('pipelineReference', {}).get('referenceName', '') for p in pipelines]
            ws.cell(row=row_idx, column=6, value=', '.join(pipeline_names))
        
        self._format_sheet_headers(ws, [headers])
    
    def _create_datasets_sheet(self, wb: Workbook, results: Dict[str, Any]):
        """Create datasets sheet"""
        ws = wb.create_sheet("Datasets")
        
        datasets = results.get('datasets', [])
        
        # Headers
        headers = ['Dataset Name', 'Dataset Type', 'Linked Service', 'Schema', 'Properties']
        
        for col_idx, header in enumerate(headers, 1):
            ws.cell(row=1, column=col_idx, value=header)
        
        # Write datasets data
        for row_idx, dataset in enumerate(datasets, 2):
            properties = dataset.get('properties', {})
            
            ws.cell(row=row_idx, column=1, value=dataset.get('name', ''))
            ws.cell(row=row_idx, column=2, value=dataset.get('type', ''))
            
            # Linked service
            linked_service_ref = properties.get('linkedServiceName', {})
            linked_service_name = linked_service_ref.get('referenceName', '') if linked_service_ref else ''
            ws.cell(row=row_idx, column=3, value=linked_service_name)
            
            # Schema info
            schema = properties.get('schema', [])
            schema_info = f"{len(schema)} columns" if schema else "No schema"
            ws.cell(row=row_idx, column=4, value=schema_info)
            
            # Properties summary
            type_properties = properties.get('typeProperties', {})
            props_summary = f"Type: {properties.get('type', 'Unknown')}"
            if 'location' in type_properties:
                location = type_properties.get('location', {})
                folder_path = location.get('folderPath', '')
                file_name = location.get('fileName', '')
                if folder_path or file_name:
                    props_summary += f", Path: {folder_path}/{file_name}"
            
            ws.cell(row=row_idx, column=5, value=props_summary)
        
        self._format_sheet_headers(ws, [headers])
    
    def _create_global_parameters_sheet(self, wb: Workbook, results: Dict[str, Any]):
        """Create global parameters sheet"""
        ws = wb.create_sheet("Global Parameters")
        
        global_params = results.get('global_parameters', {})
        
        # Headers
        headers = ['Parameter Name', 'Type', 'Default Value']
        
        for col_idx, header in enumerate(headers, 1):
            ws.cell(row=1, column=col_idx, value=header)
        
        # Write global parameters data
        row_idx = 2
        for param_name, param_config in global_params.items():
            ws.cell(row=row_idx, column=1, value=param_name)
            
            if isinstance(param_config, dict):
                ws.cell(row=row_idx, column=2, value=param_config.get('type', 'Unknown'))
                ws.cell(row=row_idx, column=3, value=str(param_config.get('value', '')))
            else:
                ws.cell(row=row_idx, column=2, value='String')
                ws.cell(row=row_idx, column=3, value=str(param_config))
            
            row_idx += 1
        
        self._format_sheet_headers(ws, [headers])
    
    def _create_pipeline_runs_sheet(self, wb: Workbook, results: Dict[str, Any]):
        """Create pipeline runs monitoring sheet"""
        ws = wb.create_sheet("Pipeline Runs")
        
        pipeline_runs = results.get('monitoring', {}).get('pipeline_runs', [])
        
        # Headers
        headers = [
            'Run ID', 'Pipeline Name', 'Status', 'Start Time', 'End Time', 
            'Duration', 'Duration (ms)', 'Invoker Type', 'Invoker Name', 
            'Parameters', 'Message', 'Is Latest'
        ]
        
        for col_idx, header in enumerate(headers, 1):
            ws.cell(row=1, column=col_idx, value=header)
        
        # Write pipeline runs data
        for row_idx, run in enumerate(pipeline_runs, 2):
            ws.cell(row=row_idx, column=1, value=run.get('run_id', ''))
            ws.cell(row=row_idx, column=2, value=run.get('pipeline_name', ''))
            ws.cell(row=row_idx, column=3, value=run.get('status', ''))
            ws.cell(row=row_idx, column=4, value=run.get('run_start', ''))
            ws.cell(row=row_idx, column=5, value=run.get('run_end', ''))
            ws.cell(row=row_idx, column=6, value=run.get('duration_formatted', ''))
            ws.cell(row=row_idx, column=7, value=run.get('duration_in_ms', ''))
            
            # Invoker information
            invoker = run.get('invoker', {})
            ws.cell(row=row_idx, column=8, value=invoker.get('invoker_type', ''))
            ws.cell(row=row_idx, column=9, value=invoker.get('name', ''))
            
            # Parameters
            parameters = run.get('parameters', {})
            param_str = ', '.join([f"{k}={v}" for k, v in parameters.items()]) if parameters else ''
            ws.cell(row=row_idx, column=10, value=param_str)
            
            ws.cell(row=row_idx, column=11, value=run.get('message', ''))
            ws.cell(row=row_idx, column=12, value='Yes' if run.get('is_latest') else 'No')
        
        self._format_sheet_headers(ws, [headers])
    
    def _create_trigger_runs_sheet(self, wb: Workbook, results: Dict[str, Any]):
        """Create trigger runs monitoring sheet"""
        ws = wb.create_sheet("Trigger Runs")
        
        trigger_runs = results.get('monitoring', {}).get('trigger_runs', [])
        
        # Headers
        headers = [
            'Trigger Run ID', 'Trigger Name', 'Trigger Type', 'Status', 
            'Trigger Time', 'Message', 'Triggered Pipelines'
        ]
        
        for col_idx, header in enumerate(headers, 1):
            ws.cell(row=1, column=col_idx, value=header)
        
        # Write trigger runs data
        for row_idx, run in enumerate(trigger_runs, 2):
            ws.cell(row=row_idx, column=1, value=run.get('trigger_run_id', ''))
            ws.cell(row=row_idx, column=2, value=run.get('trigger_name', ''))
            ws.cell(row=row_idx, column=3, value=run.get('trigger_type', ''))
            ws.cell(row=row_idx, column=4, value=run.get('status', ''))
            ws.cell(row=row_idx, column=5, value=run.get('trigger_run_timestamp', ''))
            ws.cell(row=row_idx, column=6, value=run.get('message', ''))
            
            # Triggered pipelines
            triggered_pipelines = run.get('triggered_pipelines', [])
            pipeline_names = [p.get('pipelineName', '') for p in triggered_pipelines] if triggered_pipelines else []
            ws.cell(row=row_idx, column=7, value=', '.join(pipeline_names))
        
        self._format_sheet_headers(ws, [headers])


class CSVExporter:
    """
    Export analysis results to multiple CSV files
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def export(self, analysis_results: Dict[str, Any], output_dir: str, base_filename: str):
        """
        Export analysis results to CSV files
        
        Args:
            analysis_results: Complete analysis results
            output_dir: Output directory
            base_filename: Base filename for CSV files
        """
        try:
            # Create DataFrames
            dfs = self._create_dataframes(analysis_results)
            
            # Export each DataFrame to CSV
            for sheet_name, df in dfs.items():
                filename = f"{base_filename}_{sheet_name.lower().replace(' ', '_')}.csv"
                filepath = os.path.join(output_dir, filename)
                df.to_csv(filepath, index=False)
                self.logger.info(f"CSV exported: {filepath}")
            
        except Exception as e:
            self.logger.error(f"Error exporting to CSV: {str(e)}")
            raise
    
    def _create_dataframes(self, results: Dict[str, Any]) -> Dict[str, pd.DataFrame]:
        """Create DataFrames for each analysis component"""
        dfs = {}
        
        # Pipeline Overview
        pipelines_data = []
        for pipeline in results.get('pipelines', []):
            activities = pipeline.get('activities', [])
            activity_types = list(set(activity.get('activity_type', '') for activity in activities))
            
            pipelines_data.append({
                'Pipeline Name': pipeline.get('pipeline_name', ''),
                'Description': pipeline.get('description', ''),
                'Activity Count': len(activities),
                'Activity Types': ', '.join(activity_types),
                'Parameters': len(pipeline.get('parameters', {})),
                'Variables': len(pipeline.get('variables', {}))
            })
        
        dfs['Pipeline Overview'] = pd.DataFrame(pipelines_data)
        
        # Hierarchy
        hierarchy_paths = results.get('hierarchy', {}).get('hierarchy_paths', [])
        hierarchy_data = []
        
        for path in hierarchy_paths:
            parts = path.split('->')
            hierarchy_data.append({
                'Hierarchy Path': path,
                'Depth Level': len(parts),
                'Root Pipeline': parts[0] if parts else '',
                'Leaf Pipeline': parts[-1] if parts else ''
            })
        
        dfs['Hierarchy'] = pd.DataFrame(hierarchy_data)
        
        # Activities Detail
        activities_data = []
        for pipeline in results.get('pipelines', []):
            pipeline_name = pipeline.get('pipeline_name', '')
            for activity in pipeline.get('activities', []):
                activity_data = {
                    'Pipeline Name': pipeline_name,
                    'Activity Name': activity.get('activity_name', ''),
                    'Activity Type': activity.get('activity_type', ''),
                    'Description': activity.get('description', ''),
                }
                
                # Add dependencies
                deps = activity.get('depends_on', [])
                activity_data['Dependencies'] = ', '.join([dep.get('activity', '') for dep in deps])
                
                # Add source/sink info for Copy activities
                if activity.get('activity_type') == 'Copy':
                    source_details = activity.get('source_details', {})
                    sink_details = activity.get('sink_details', {})
                    
                    activity_data.update({
                        'Source Type': source_details.get('source_type', ''),
                        'Source Dataset': source_details.get('source_dataset', {}).get('reference_name', ''),
                        'Sink Type': sink_details.get('sink_type', ''),
                        'Sink Dataset': sink_details.get('sink_dataset', {}).get('reference_name', '')
                    })
                
                activities_data.append(activity_data)
        
        dfs['Activities'] = pd.DataFrame(activities_data)
        
        # Linked Services
        services_data = []
        for service in results.get('linked_services', []):
            services_data.append({
                'Service Name': service.get('name', ''),
                'Service Type': service.get('type', ''),
                'Properties Type': service.get('properties', {}).get('type', '')
            })
        
        dfs['Linked Services'] = pd.DataFrame(services_data)
        
        return dfs
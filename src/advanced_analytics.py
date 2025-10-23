"""
Advanced Analytics Module for ADF Pipeline Analyzer
Provides performance analytics, data lineage, and optimization recommendations
"""

import pandas as pd
import networkx as nx
from typing import Dict, List, Any, Tuple
from datetime import datetime, timedelta
import logging

class AdvancedAnalytics:
    """
    Advanced analytics for ADF pipelines including performance analysis,
    data lineage, and optimization recommendations
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def analyze_performance_trends(self, pipeline_runs: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Analyze pipeline performance trends and identify bottlenecks
        
        Args:
            pipeline_runs: List of pipeline run data
            
        Returns:
            Performance analysis results
        """
        try:
            if not pipeline_runs:
                return {"error": "No pipeline runs data available"}
            
            # Convert to DataFrame for easier analysis
            df = pd.DataFrame(pipeline_runs)
            
            # Performance metrics
            performance_analysis = {
                "execution_trends": self._analyze_execution_trends(df),
                "bottlenecks": self._identify_bottlenecks(df),
                "success_rates": self._calculate_success_rates(df),
                "duration_analysis": self._analyze_duration_patterns(df),
                "failure_analysis": self._analyze_failure_patterns(df)
            }
            
            return performance_analysis
            
        except Exception as e:
            self.logger.error(f"Error analyzing performance trends: {str(e)}")
            return {"error": str(e)}
    
    def _analyze_execution_trends(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze execution frequency and timing trends"""
        try:
            # Convert timestamps
            df['run_start'] = pd.to_datetime(df['run_start'])
            df['hour'] = df['run_start'].dt.hour
            df['day_of_week'] = df['run_start'].dt.day_name()
            
            trends = {
                "executions_by_hour": df['hour'].value_counts().sort_index().to_dict(),
                "executions_by_day": df['day_of_week'].value_counts().to_dict(),
                "executions_by_pipeline": df['pipeline_name'].value_counts().to_dict(),
                "daily_execution_count": df.groupby(df['run_start'].dt.date).size().to_dict()
            }
            
            return trends
            
        except Exception as e:
            self.logger.error(f"Error analyzing execution trends: {str(e)}")
            return {}
    
    def _identify_bottlenecks(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Identify performance bottlenecks"""
        try:
            # Filter successful runs for accurate duration analysis
            successful_runs = df[df['status'] == 'Succeeded'].copy()
            
            if successful_runs.empty:
                return {"message": "No successful runs to analyze"}
            
            # Duration analysis
            successful_runs['duration_minutes'] = successful_runs['duration_in_ms'] / (1000 * 60)
            
            bottlenecks = {
                "longest_running_pipelines": (
                    successful_runs.groupby('pipeline_name')['duration_minutes']
                    .agg(['mean', 'max', 'count'])
                    .round(2)
                    .sort_values('mean', ascending=False)
                    .head(10)
                    .to_dict('index')
                ),
                "most_variable_durations": (
                    successful_runs.groupby('pipeline_name')['duration_minutes']
                    .agg(['std', 'mean'])
                    .assign(cv=lambda x: (x['std'] / x['mean']).round(2))
                    .sort_values('cv', ascending=False)
                    .head(5)
                    .to_dict('index')
                ),
                "average_duration_by_pipeline": (
                    successful_runs.groupby('pipeline_name')['duration_minutes']
                    .mean()
                    .round(2)
                    .sort_values(ascending=False)
                    .to_dict()
                )
            }
            
            return bottlenecks
            
        except Exception as e:
            self.logger.error(f"Error identifying bottlenecks: {str(e)}")
            return {}
    
    def _calculate_success_rates(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Calculate success rates and reliability metrics"""
        try:
            total_runs = len(df)
            
            if total_runs == 0:
                return {"message": "No runs to analyze"}
            
            # Overall success rates
            status_counts = df['status'].value_counts()
            success_rate = (status_counts.get('Succeeded', 0) / total_runs) * 100
            
            # Success rates by pipeline
            pipeline_success = (
                df.groupby('pipeline_name')['status']
                .apply(lambda x: (x == 'Succeeded').sum() / len(x) * 100)
                .round(2)
                .sort_values(ascending=False)
                .to_dict()
            )
            
            # Reliability metrics
            success_rates = {
                "overall_success_rate": round(success_rate, 2),
                "status_distribution": status_counts.to_dict(),
                "pipeline_success_rates": pipeline_success,
                "most_reliable_pipelines": dict(list(pipeline_success.items())[:5]),
                "least_reliable_pipelines": dict(list(pipeline_success.items())[-5:])
            }
            
            return success_rates
            
        except Exception as e:
            self.logger.error(f"Error calculating success rates: {str(e)}")
            return {}
    
    def _analyze_duration_patterns(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze duration patterns and trends"""
        try:
            successful_runs = df[df['status'] == 'Succeeded'].copy()
            
            if successful_runs.empty:
                return {"message": "No successful runs for duration analysis"}
            
            successful_runs['duration_minutes'] = successful_runs['duration_in_ms'] / (1000 * 60)
            successful_runs['run_start'] = pd.to_datetime(successful_runs['run_start'])
            
            duration_patterns = {
                "average_duration": successful_runs['duration_minutes'].mean(),
                "median_duration": successful_runs['duration_minutes'].median(),
                "duration_percentiles": {
                    "p50": successful_runs['duration_minutes'].quantile(0.5),
                    "p75": successful_runs['duration_minutes'].quantile(0.75),
                    "p90": successful_runs['duration_minutes'].quantile(0.9),
                    "p95": successful_runs['duration_minutes'].quantile(0.95)
                },
                "duration_by_time_of_day": (
                    successful_runs.groupby(successful_runs['run_start'].dt.hour)['duration_minutes']
                    .mean()
                    .round(2)
                    .to_dict()
                )
            }
            
            return duration_patterns
            
        except Exception as e:
            self.logger.error(f"Error analyzing duration patterns: {str(e)}")
            return {}
    
    def _analyze_failure_patterns(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze failure patterns and common issues"""
        try:
            failed_runs = df[df['status'].isin(['Failed', 'Cancelled'])].copy()
            
            if failed_runs.empty:
                return {"message": "No failed runs to analyze"}
            
            failure_patterns = {
                "failure_count_by_pipeline": failed_runs['pipeline_name'].value_counts().to_dict(),
                "failure_types": failed_runs['status'].value_counts().to_dict(),
                "common_failure_messages": self._extract_common_errors(failed_runs),
                "failure_frequency_by_hour": (
                    pd.to_datetime(failed_runs['run_start']).dt.hour.value_counts().sort_index().to_dict()
                )
            }
            
            return failure_patterns
            
        except Exception as e:
            self.logger.error(f"Error analyzing failure patterns: {str(e)}")
            return {}
    
    def _extract_common_errors(self, failed_runs: pd.DataFrame) -> Dict[str, int]:
        """Extract and categorize common error messages"""
        try:
            error_messages = failed_runs['message'].dropna()
            
            if error_messages.empty:
                return {}
            
            # Count occurrences of error messages
            error_counts = error_messages.value_counts().head(10).to_dict()
            
            return error_counts
            
        except Exception as e:
            self.logger.error(f"Error extracting common errors: {str(e)}")
            return {}
    
    def build_data_lineage_graph(self, pipelines: List[Dict[str, Any]], 
                                datasets: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Build data lineage graph showing data flow relationships
        
        Args:
            pipelines: Parsed pipeline data
            datasets: Dataset information
            
        Returns:
            Data lineage graph and analysis
        """
        try:
            # Create directed graph for data lineage
            lineage_graph = nx.DiGraph()
            
            # Add datasets as nodes
            for dataset in datasets:
                dataset_name = dataset.get('name', '')
                lineage_graph.add_node(dataset_name, 
                                     node_type='dataset',
                                     dataset_type=dataset.get('type', ''),
                                     properties=dataset.get('properties', {}))
            
            # Add pipelines and their data relationships
            for pipeline in pipelines:
                pipeline_name = pipeline.get('pipeline_name', '')
                
                # Add pipeline as node
                lineage_graph.add_node(pipeline_name, 
                                     node_type='pipeline',
                                     activity_count=len(pipeline.get('activities', [])))
                
                # Analyze activities for data relationships
                for activity in pipeline.get('activities', []):
                    if activity.get('activity_type') == 'Copy':
                        source_details = activity.get('source_details', {})
                        sink_details = activity.get('sink_details', {})
                        
                        source_dataset = source_details.get('source_dataset', {}).get('reference_name')
                        sink_dataset = sink_details.get('sink_dataset', {}).get('reference_name')
                        
                        if source_dataset and sink_dataset:
                            # Add edge showing data flow
                            lineage_graph.add_edge(source_dataset, sink_dataset,
                                                 pipeline=pipeline_name,
                                                 activity=activity.get('activity_name'),
                                                 transformation=activity.get('transformations', []))
            
            # Analyze lineage patterns
            lineage_analysis = {
                "total_nodes": lineage_graph.number_of_nodes(),
                "total_edges": lineage_graph.number_of_edges(),
                "source_datasets": [node for node in lineage_graph.nodes() 
                                  if lineage_graph.in_degree(node) == 0 and 
                                  lineage_graph.nodes[node].get('node_type') == 'dataset'],
                "sink_datasets": [node for node in lineage_graph.nodes() 
                                if lineage_graph.out_degree(node) == 0 and 
                                lineage_graph.nodes[node].get('node_type') == 'dataset'],
                "most_connected_datasets": dict(sorted(
                    {node: lineage_graph.degree(node) for node in lineage_graph.nodes() 
                     if lineage_graph.nodes[node].get('node_type') == 'dataset'}.items(),
                    key=lambda x: x[1], reverse=True)[:10]),
                "longest_data_paths": self._find_longest_paths(lineage_graph)
            }
            
            return {
                "graph": lineage_graph,
                "analysis": lineage_analysis
            }
            
        except Exception as e:
            self.logger.error(f"Error building data lineage graph: {str(e)}")
            return {"error": str(e)}
    
    def _find_longest_paths(self, graph: nx.DiGraph) -> List[List[str]]:
        """Find the longest data lineage paths"""
        try:
            # Find all simple paths between source and sink datasets
            source_nodes = [node for node in graph.nodes() 
                           if graph.in_degree(node) == 0]
            sink_nodes = [node for node in graph.nodes() 
                         if graph.out_degree(node) == 0]
            
            longest_paths = []
            
            for source in source_nodes:
                for sink in sink_nodes:
                    try:
                        paths = list(nx.all_simple_paths(graph, source, sink, cutoff=10))
                        longest_paths.extend(paths)
                    except nx.NetworkXNoPath:
                        continue
            
            # Sort by length and return top 5
            longest_paths.sort(key=len, reverse=True)
            return longest_paths[:5]
            
        except Exception as e:
            self.logger.error(f"Error finding longest paths: {str(e)}")
            return []
    
    def generate_optimization_recommendations(self, analysis_results: Dict[str, Any]) -> List[Dict[str, str]]:
        """
        Generate optimization recommendations based on analysis
        
        Args:
            analysis_results: Complete analysis results
            
        Returns:
            List of optimization recommendations
        """
        recommendations = []
        
        try:
            # Performance recommendations
            monitoring_data = analysis_results.get('monitoring', {})
            pipeline_runs = monitoring_data.get('pipeline_runs', [])
            
            if pipeline_runs:
                performance_analysis = self.analyze_performance_trends(pipeline_runs)
                
                # Check success rates
                success_rates = performance_analysis.get('success_rates', {})
                overall_success = success_rates.get('overall_success_rate', 100)
                
                if overall_success < 90:
                    recommendations.append({
                        "type": "Reliability",
                        "priority": "High",
                        "title": "Improve Pipeline Reliability",
                        "description": f"Overall success rate is {overall_success}%. Consider adding retry policies and error handling.",
                        "action": "Review failed pipeline runs and implement proper error handling"
                    })
                
                # Check for long-running pipelines
                bottlenecks = performance_analysis.get('bottlenecks', {})
                longest_running = bottlenecks.get('longest_running_pipelines', {})
                
                for pipeline, metrics in list(longest_running.items())[:3]:
                    if metrics.get('mean', 0) > 60:  # More than 60 minutes
                        recommendations.append({
                            "type": "Performance",
                            "priority": "Medium",
                            "title": f"Optimize Long-Running Pipeline: {pipeline}",
                            "description": f"Average runtime: {metrics.get('mean', 0)} minutes. Consider parallelization or optimization.",
                            "action": "Review activities for parallel execution opportunities"
                        })
            
            # Architecture recommendations
            pipelines = analysis_results.get('pipelines', [])
            total_pipelines = len(pipelines)
            
            # Check for complex pipelines
            complex_pipelines = [p for p in pipelines if len(p.get('activities', [])) > 20]
            if complex_pipelines:
                recommendations.append({
                    "type": "Architecture",
                    "priority": "Medium",
                    "title": "Simplify Complex Pipelines",
                    "description": f"{len(complex_pipelines)} pipelines have >20 activities. Consider breaking into smaller pipelines.",
                    "action": "Refactor complex pipelines into modular, reusable components"
                })
            
            # Security recommendations
            linked_services = analysis_results.get('linked_services', [])
            
            # Check for credential types (basic recommendation)
            recommendations.append({
                "type": "Security",
                "priority": "High",
                "title": "Review Credential Management",
                "description": f"Review {len(linked_services)} linked services for proper credential management.",
                "action": "Ensure all credentials use Azure Key Vault or Managed Identity"
            })
            
            # Monitoring recommendations
            triggers = analysis_results.get('triggers', [])
            if not triggers:
                recommendations.append({
                    "type": "Automation",
                    "priority": "Low",
                    "title": "Add Automated Triggers",
                    "description": "No triggers found. Consider adding schedule or event-based triggers for automation.",
                    "action": "Implement appropriate triggers for pipeline automation"
                })
            
            return recommendations
            
        except Exception as e:
            self.logger.error(f"Error generating recommendations: {str(e)}")
            return []
    
    def calculate_cost_insights(self, pipeline_runs: List[Dict[str, Any]], 
                              analysis_results: Dict[str, Any]) -> Dict[str, Any]:
        """
        Calculate cost insights and optimization opportunities
        
        Args:
            pipeline_runs: Pipeline execution data
            analysis_results: Complete analysis results
            
        Returns:
            Cost analysis and optimization suggestions
        """
        try:
            if not pipeline_runs:
                return {"message": "No pipeline runs data for cost analysis"}
            
            # Basic cost analysis (simplified - would need Azure pricing data for accuracy)
            df = pd.DataFrame(pipeline_runs)
            successful_runs = df[df['status'] == 'Succeeded'].copy()
            
            if successful_runs.empty:
                return {"message": "No successful runs for cost analysis"}
            
            successful_runs['duration_hours'] = successful_runs['duration_in_ms'] / (1000 * 60 * 60)
            
            cost_insights = {
                "execution_statistics": {
                    "total_execution_hours": successful_runs['duration_hours'].sum(),
                    "average_execution_time": successful_runs['duration_hours'].mean(),
                    "most_resource_intensive_pipelines": (
                        successful_runs.groupby('pipeline_name')['duration_hours']
                        .sum()
                        .sort_values(ascending=False)
                        .head(10)
                        .to_dict()
                    )
                },
                "optimization_opportunities": {
                    "parallel_execution_candidates": self._identify_parallel_candidates(analysis_results),
                    "schedule_optimization": self._analyze_schedule_optimization(successful_runs),
                    "resource_right_sizing": self._suggest_resource_optimization(successful_runs)
                }
            }
            
            return cost_insights
            
        except Exception as e:
            self.logger.error(f"Error calculating cost insights: {str(e)}")
            return {"error": str(e)}
    
    def _identify_parallel_candidates(self, analysis_results: Dict[str, Any]) -> List[str]:
        """Identify pipelines that could benefit from parallel execution"""
        try:
            candidates = []
            pipelines = analysis_results.get('pipelines', [])
            
            for pipeline in pipelines:
                activities = pipeline.get('activities', [])
                # Look for sequential activities that could run in parallel
                independent_activities = [a for a in activities if not a.get('depends_on')]
                
                if len(independent_activities) > 3:
                    candidates.append(pipeline.get('pipeline_name', ''))
            
            return candidates
            
        except Exception as e:
            self.logger.error(f"Error identifying parallel candidates: {str(e)}")
            return []
    
    def _analyze_schedule_optimization(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze execution timing for schedule optimization"""
        try:
            df['run_start'] = pd.to_datetime(df['run_start'])
            df['hour'] = df['run_start'].dt.hour
            
            # Find peak and off-peak hours
            hourly_execution_count = df['hour'].value_counts().sort_index()
            peak_hours = hourly_execution_count.nlargest(3).index.tolist()
            off_peak_hours = hourly_execution_count.nsmallest(3).index.tolist()
            
            return {
                "peak_execution_hours": peak_hours,
                "off_peak_hours": off_peak_hours,
                "recommendation": f"Consider moving non-critical pipelines to off-peak hours: {off_peak_hours}"
            }
            
        except Exception as e:
            self.logger.error(f"Error analyzing schedule optimization: {str(e)}")
            return {}
    
    def _suggest_resource_optimization(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Suggest resource optimization based on execution patterns"""
        try:
            # Group by pipeline and analyze execution patterns
            pipeline_stats = df.groupby('pipeline_name').agg({
                'duration_hours': ['mean', 'std', 'count']
            }).round(3)
            
            # Flatten column names
            pipeline_stats.columns = ['avg_duration', 'duration_std', 'execution_count']
            
            # Identify optimization opportunities
            short_running = pipeline_stats[pipeline_stats['avg_duration'] < 0.1]  # Less than 6 minutes
            long_running = pipeline_stats[pipeline_stats['avg_duration'] > 2]     # More than 2 hours
            
            return {
                "short_running_pipelines": short_running.index.tolist(),
                "long_running_pipelines": long_running.index.tolist(),
                "recommendations": {
                    "short_running": "Consider batching or reducing overhead",
                    "long_running": "Consider breaking into smaller pipelines or optimizing activities"
                }
            }
            
        except Exception as e:
            self.logger.error(f"Error suggesting resource optimization: {str(e)}")
            return {}
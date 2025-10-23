"""
Hierarchy Builder Module
Builds pipeline execution hierarchies and relationships
"""

import logging
from typing import Dict, List, Any, Set, Tuple
import networkx as nx

class HierarchyBuilder:
    """
    Builds hierarchical relationships between pipelines and activities
    Creates parent->child mappings and execution flow analysis
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def build_hierarchy(self, parsed_pipelines: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Build complete hierarchy information for all pipelines
        
        Args:
            parsed_pipelines: List of parsed pipeline data
            
        Returns:
            Dictionary containing hierarchy information
        """
        try:
            # Build pipeline execution graph
            pipeline_graph = self._build_pipeline_graph(parsed_pipelines)
            
            # Generate hierarchy paths
            hierarchy_paths = self._generate_hierarchy_paths(pipeline_graph, parsed_pipelines)
            
            # Build activity dependency graph for each pipeline
            activity_dependencies = {}
            for pipeline in parsed_pipelines:
                pipeline_name = pipeline['pipeline_name']
                activity_graph = self._build_activity_graph(pipeline['activities'])
                activity_dependencies[pipeline_name] = {
                    'graph': activity_graph,
                    'execution_order': self._get_execution_order(activity_graph),
                    'parallel_groups': self._find_parallel_groups(activity_graph)
                }
            
            return {
                'pipeline_relationships': pipeline_graph,
                'hierarchy_paths': hierarchy_paths,
                'activity_dependencies': activity_dependencies,
                'execution_flows': self._build_execution_flows(parsed_pipelines),
                'summary_stats': self._calculate_hierarchy_stats(parsed_pipelines, pipeline_graph)
            }
            
        except Exception as e:
            self.logger.error(f"Error building hierarchy: {str(e)}")
            raise
    
    def _build_pipeline_graph(self, parsed_pipelines: List[Dict[str, Any]]) -> Dict[str, List[str]]:
        """
        Build graph showing which pipelines call other pipelines
        
        Returns:
            Dictionary mapping parent pipeline to list of child pipelines
        """
        pipeline_graph = {}
        
        for pipeline in parsed_pipelines:
            pipeline_name = pipeline['pipeline_name']
            child_pipelines = []
            
            # Look for ExecutePipeline activities
            for activity in pipeline.get('activities', []):
                if activity['activity_type'] == 'ExecutePipeline':
                    target_pipeline = activity.get('target_pipeline', {}).get('reference_name', '')
                    if target_pipeline:
                        child_pipelines.append(target_pipeline)
                
                # Check nested activities (ForEach, If conditions)
                child_pipelines.extend(self._find_nested_pipeline_calls(activity))
            
            pipeline_graph[pipeline_name] = child_pipelines
        
        return pipeline_graph
    
    def _find_nested_pipeline_calls(self, activity: Dict[str, Any]) -> List[str]:
        """Find pipeline calls in nested activities"""
        nested_calls = []
        
        # ForEach activities
        if activity['activity_type'] == 'ForEach':
            for nested_activity in activity.get('nested_activities', []):
                if nested_activity['activity_type'] == 'ExecutePipeline':
                    target = nested_activity.get('target_pipeline', {}).get('reference_name', '')
                    if target:
                        nested_calls.append(target)
                nested_calls.extend(self._find_nested_pipeline_calls(nested_activity))
        
        # If condition activities
        elif activity['activity_type'] == 'If':
            for nested_activity in activity.get('if_true_activities', []):
                if nested_activity['activity_type'] == 'ExecutePipeline':
                    target = nested_activity.get('target_pipeline', {}).get('reference_name', '')
                    if target:
                        nested_calls.append(target)
                nested_calls.extend(self._find_nested_pipeline_calls(nested_activity))
            
            for nested_activity in activity.get('if_false_activities', []):
                if nested_activity['activity_type'] == 'ExecutePipeline':
                    target = nested_activity.get('target_pipeline', {}).get('reference_name', '')
                    if target:
                        nested_calls.append(target)
                nested_calls.extend(self._find_nested_pipeline_calls(nested_activity))
        
        return nested_calls
    
    def _generate_hierarchy_paths(self, pipeline_graph: Dict[str, List[str]], 
                                parsed_pipelines: List[Dict[str, Any]]) -> List[str]:
        """
        Generate hierarchy path strings showing pipeline relationships
        Format: main_pipeline->child_pipeline1->child_pipeline1_1
        """
        hierarchy_paths = []
        pipeline_names = {p['pipeline_name'] for p in parsed_pipelines}
        
        # Find root pipelines (not called by any other pipeline)
        called_pipelines = set()
        for children in pipeline_graph.values():
            called_pipelines.update(children)
        
        root_pipelines = pipeline_names - called_pipelines
        
        # Generate paths from each root
        for root in root_pipelines:
            paths = self._generate_paths_from_root(root, pipeline_graph, set())
            hierarchy_paths.extend(paths)
        
        # Handle orphaned pipelines (no connections)
        orphaned = pipeline_names - set(pipeline_graph.keys()) - called_pipelines
        for orphan in orphaned:
            hierarchy_paths.append(orphan)
        
        return sorted(hierarchy_paths)
    
    def _generate_paths_from_root(self, current_pipeline: str, 
                                pipeline_graph: Dict[str, List[str]], 
                                visited: Set[str], 
                                current_path: str = "") -> List[str]:
        """
        Recursively generate all paths from a root pipeline
        """
        if current_pipeline in visited:
            # Circular dependency detected
            return [current_path + current_pipeline + " (CIRCULAR)"]
        
        visited = visited.copy()
        visited.add(current_pipeline)
        
        new_path = current_path + current_pipeline
        children = pipeline_graph.get(current_pipeline, [])
        
        if not children:
            # Leaf node
            return [new_path]
        
        paths = []
        for child in children:
            child_paths = self._generate_paths_from_root(child, pipeline_graph, visited, new_path + "->")
            paths.extend(child_paths)
        
        return paths
    
    def _build_activity_graph(self, activities: List[Dict[str, Any]]) -> nx.DiGraph:
        """
        Build directed graph of activity dependencies within a pipeline
        """
        graph = nx.DiGraph()
        
        # Add all activities as nodes
        for activity in activities:
            activity_name = activity['activity_name']
            graph.add_node(activity_name, **activity)
        
        # Add dependency edges
        for activity in activities:
            activity_name = activity['activity_name']
            dependencies = activity.get('depends_on', [])
            
            for dep in dependencies:
                dep_activity = dep.get('activity', '')
                if dep_activity and dep_activity in graph:
                    graph.add_edge(dep_activity, activity_name, 
                                 conditions=dep.get('dependency_conditions', []))
        
        return graph
    
    def _get_execution_order(self, activity_graph: nx.DiGraph) -> List[List[str]]:
        """
        Get topological execution order of activities
        Returns list of lists where each inner list contains activities that can run in parallel
        """
        try:
            # Get topological sort
            topo_sort = list(nx.topological_sort(activity_graph))
            
            # Group by execution level
            levels = []
            remaining_nodes = set(topo_sort)
            
            while remaining_nodes:
                # Find nodes with no dependencies in remaining set
                current_level = []
                for node in topo_sort:
                    if node in remaining_nodes:
                        # Check if all dependencies are already processed
                        predecessors = set(activity_graph.predecessors(node))
                        if not (predecessors & remaining_nodes):
                            current_level.append(node)
                
                if not current_level:
                    # Shouldn't happen with DAG, but handle gracefully
                    current_level = list(remaining_nodes)
                
                levels.append(current_level)
                remaining_nodes -= set(current_level)
            
            return levels
            
        except nx.NetworkXError:
            # Cycle detected
            return [[node] for node in activity_graph.nodes()]
    
    def _find_parallel_groups(self, activity_graph: nx.DiGraph) -> List[List[str]]:
        """
        Find groups of activities that can execute in parallel
        """
        execution_levels = self._get_execution_order(activity_graph)
        parallel_groups = [level for level in execution_levels if len(level) > 1]
        return parallel_groups
    
    def _build_execution_flows(self, parsed_pipelines: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Build detailed execution flow information for each pipeline
        """
        execution_flows = {}
        
        for pipeline in parsed_pipelines:
            pipeline_name = pipeline['pipeline_name']
            activities = pipeline.get('activities', [])
            
            # Analyze data flow
            data_sources = []
            data_sinks = []
            transformations = []
            
            for activity in activities:
                activity_type = activity['activity_type']
                
                if activity_type == 'Copy':
                    source_info = activity.get('source_details', {})
                    sink_info = activity.get('sink_details', {})
                    
                    if source_info.get('source_dataset', {}).get('reference_name'):
                        data_sources.append({
                            'activity': activity['activity_name'],
                            'dataset': source_info.get('source_dataset', {}).get('reference_name'),
                            'type': source_info.get('source_type', ''),
                            'linked_service': source_info.get('source_linked_service', {}).get('name', '')
                        })
                    
                    if sink_info.get('sink_dataset', {}).get('reference_name'):
                        data_sinks.append({
                            'activity': activity['activity_name'],
                            'dataset': sink_info.get('sink_dataset', {}).get('reference_name'),
                            'type': sink_info.get('sink_type', ''),
                            'linked_service': sink_info.get('sink_linked_service', {}).get('name', '')
                        })
                    
                    activity_transformations = activity.get('transformations', [])
                    if activity_transformations:
                        transformations.extend([{
                            'activity': activity['activity_name'],
                            'transformation_type': t.get('type', ''),
                            'details': t.get('details', {})
                        } for t in activity_transformations])
                
                elif activity_type == 'DataFlow':
                    transformations.append({
                        'activity': activity['activity_name'],
                        'transformation_type': 'dataflow',
                        'dataflow_name': activity.get('dataflow_reference', ''),
                        'compute_type': activity.get('compute_type', '')
                    })
            
            execution_flows[pipeline_name] = {
                'data_sources': data_sources,
                'data_sinks': data_sinks,
                'transformations': transformations,
                'activity_count': len(activities),
                'activity_types': list(set(activity['activity_type'] for activity in activities))
            }
        
        return execution_flows
    
    def _calculate_hierarchy_stats(self, parsed_pipelines: List[Dict[str, Any]], 
                                 pipeline_graph: Dict[str, List[str]]) -> Dict[str, Any]:
        """
        Calculate summary statistics for the hierarchy
        """
        total_pipelines = len(parsed_pipelines)
        
        # Count pipeline relationships
        parent_pipelines = len([p for p, children in pipeline_graph.items() if children])
        child_pipeline_calls = sum(len(children) for children in pipeline_graph.values())
        
        # Activity statistics
        total_activities = sum(len(p.get('activities', [])) for p in parsed_pipelines)
        activity_types = {}
        
        for pipeline in parsed_pipelines:
            for activity in pipeline.get('activities', []):
                activity_type = activity['activity_type']
                activity_types[activity_type] = activity_types.get(activity_type, 0) + 1
        
        return {
            'total_pipelines': total_pipelines,
            'parent_pipelines': parent_pipelines,
            'child_pipeline_calls': child_pipeline_calls,
            'total_activities': total_activities,
            'activity_type_distribution': activity_types,
            'average_activities_per_pipeline': total_activities / total_pipelines if total_pipelines > 0 else 0
        }
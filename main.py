"""
Azure Data Factory Pipeline Analyzer - Main Entry Point
Command-line interface for ADF pipeline analysis
"""

import argparse
import sys
import os
import json
from datetime import datetime
from src.adf_analyzer import ADFAnalyzer

def main():
    """Main entry point for the ADF analyzer"""
    parser = argparse.ArgumentParser(
        description='Analyze Azure Data Factory pipelines and generate comprehensive reports'
    )
    
    # Required arguments
    parser.add_argument(
        '--subscription-id', 
        required=False,
        help='Azure subscription ID (can also be set via AZURE_SUBSCRIPTION_ID env var)'
    )
    parser.add_argument(
        '--resource-group',
        required=False,
        help='Azure resource group name (can also be set via AZURE_RESOURCE_GROUP_NAME env var)'
    )
    parser.add_argument(
        '--factory-name',
        required=False,
        help='Azure Data Factory name (can also be set via AZURE_DATA_FACTORY_NAME env var)'
    )
    
    # Optional arguments
    parser.add_argument(
        '--output-dir',
        default='output',
        help='Output directory for generated reports (default: output)'
    )
    parser.add_argument(
        '--format',
        choices=['excel', 'csv', 'json', 'all'],
        default='excel',
        help='Output format (default: excel)'
    )
    parser.add_argument(
        '--filename',
        help='Base filename for output files (default: adf_analysis_TIMESTAMP)'
    )
    parser.add_argument(
        '--include-monitoring',
        action='store_true',
        default=True,
        help='Include monitoring data (pipeline runs, trigger runs) (default: True)'
    )
    parser.add_argument(
        '--no-monitoring',
        action='store_true',
        help='Exclude monitoring data for faster analysis'
    )
    parser.add_argument(
        '--monitoring-days',
        type=int,
        default=7,
        help='Number of days of monitoring data to retrieve (default: 7)'
    )
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose logging'
    )
    
    args = parser.parse_args()
    
    # Set up logging level
    if args.verbose:
        import logging
        logging.basicConfig(level=logging.DEBUG)
    
    try:
        # Initialize analyzer
        print("🚀 Initializing Azure Data Factory Analyzer...")
        print("📋 Authentication Methods Available:")
        print("   1. Service Principal (via .env file)")
        print("   2. Azure CLI (az login)")
        print("   3. Managed Identity (when running on Azure)")
        print("   4. Interactive Browser (fallback)")
        print()
        
        analyzer = ADFAnalyzer(
            subscription_id=args.subscription_id,
            resource_group=args.resource_group,
            factory_name=args.factory_name
        )
        
        # Determine monitoring settings
        include_monitoring = not args.no_monitoring
        monitoring_days = args.monitoring_days if include_monitoring else 0
        
        print("Starting comprehensive ADF analysis...")
        if include_monitoring:
            print(f"Including monitoring data for last {monitoring_days} days...")
        else:
            print("Excluding monitoring data...")
        print("This may take a few minutes depending on the ADF size and monitoring data...")
        
        # Perform analysis
        results = analyzer.analyze_all_pipelines(
            include_monitoring=include_monitoring,
            monitoring_days=monitoring_days
        )
        
        # Generate output filename if not provided
        if not args.filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            base_filename = f"adf_analysis_{timestamp}"
        else:
            base_filename = args.filename
        
        # Create output directory
        os.makedirs(args.output_dir, exist_ok=True)
        
        # Export results based on format
        print(f"\nGenerating reports in '{args.format}' format...")
        
        if args.format in ['excel', 'all']:
            excel_file = os.path.join(args.output_dir, f"{base_filename}.xlsx")
            analyzer.export_to_excel(results, excel_file)
            print(f"✓ Excel report: {excel_file}")
        
        if args.format in ['csv', 'all']:
            analyzer.export_to_csv(results, args.output_dir, base_filename)
            print(f"✓ CSV reports: {args.output_dir}/{base_filename}_*.csv")
        
        if args.format in ['json', 'all']:
            json_file = os.path.join(args.output_dir, f"{base_filename}.json")
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(results, f, indent=2, default=str)
            print(f"✓ JSON report: {json_file}")
        
        # Print summary
        summary = results.get('summary', {})
        hierarchy_stats = results.get('hierarchy', {}).get('summary_stats', {})
        
        print(f"\n🎉 Analysis completed successfully!")
        print(f"📊 ADF Components Summary:")
        print(f"   • Total Pipelines: {summary.get('total_pipelines', 0)}")
        print(f"   • Total Activities: {hierarchy_stats.get('total_activities', 0)}")
        print(f"   • Parent Pipelines: {hierarchy_stats.get('parent_pipelines', 0)}")
        print(f"   • Total Linked Services: {summary.get('total_linked_services', 0)}")
        print(f"   • Total Triggers: {summary.get('total_triggers', 0)}")
        print(f"   • Total Datasets: {summary.get('total_datasets', 0)}")
        print(f"   • Global Parameters: {summary.get('total_global_parameters', 0)}")
        
        # Show monitoring summary if included
        if include_monitoring:
            print(f"\n📈 Monitoring Summary ({monitoring_days} days):")
            print(f"   • Pipeline Runs: {summary.get('total_pipeline_runs', 0)}")
            print(f"   • Successful Pipeline Runs: {summary.get('successful_pipeline_runs', 0)}")
            print(f"   • Failed Pipeline Runs: {summary.get('failed_pipeline_runs', 0)}")
            print(f"   • Trigger Runs: {summary.get('total_trigger_runs', 0)}")
            print(f"   • Successful Trigger Runs: {summary.get('successful_trigger_runs', 0)}")
            print(f"   • Failed Trigger Runs: {summary.get('failed_trigger_runs', 0)}")
        
        # Show hierarchy paths if any exist
        hierarchy_paths = results.get('hierarchy', {}).get('hierarchy_paths', [])
        if hierarchy_paths:
            print(f"\n🔗 Pipeline Hierarchies Found:")
            for i, path in enumerate(hierarchy_paths[:5], 1):  # Show first 5
                print(f"   {i}. {path}")
            if len(hierarchy_paths) > 5:
                print(f"   ... and {len(hierarchy_paths) - 5} more")
        
        return 0
        
    except KeyboardInterrupt:
        print("\n❌ Analysis interrupted by user")
        return 1
        
    except Exception as e:
        print(f"\n❌ Error during analysis: {str(e)}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
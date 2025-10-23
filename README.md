# Azure Data Factory Pipeline Analyzer

A Python tool for comprehensive analysis of Azure Data Factory pipelines, providing detailed hierarchical information, activity types, source/target details, and linked service connections.

## Features

### **📊 Complete ADF Metadata Analysis**
- Extract all ADF pipelines with full activity details
- Analyze all triggers (schedule, event-based, manual)
- Map all datasets with schema information
- Extract global parameters and configurations
- Identify all linked services and connections

### **🔗 Relationship & Hierarchy Analysis** 
- Build pipeline parent→child hierarchies
- Map activity dependencies and execution order
- Analyze data flow from source to target
- Identify transformation patterns and operations

### **📈 Comprehensive Monitoring Data**
- Pipeline run history with start/end times and duration
- Trigger run details with execution status
- Activity-level execution information
- Success/failure rates and error analysis
- Run parameters and invoker information

### **📤 Multi-Format Export**
- Professional Excel reports (9+ sheets)
- CSV files for data processing
- JSON format for programmatic access
- Formatted tables with auto-sizing and styling

## Prerequisites

- Python 3.8 or higher
- Azure subscription with Data Factory resources
- Appropriate Azure permissions to read Data Factory resources

## Setup

1. **Create and activate virtual environment:**
```bash
python -m venv .venv
.venv\Scripts\activate  # On Windows
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Configure Azure credentials - Choose ONE method:**

### Option 1: Azure CLI Authentication (Recommended for Development)
```bash
# Login to Azure
az login

# Verify your login
az account show
```

### Option 2: Service Principal Authentication (Recommended for Automation)
1. Create a Service Principal:
```bash
az ad sp create-for-rbac --name "ADF-Pipeline-Analyzer" \
  --role "Data Factory Contributor" \
  --scopes "/subscriptions/YOUR_SUBSCRIPTION_ID"
```

2. Copy `.env.example` to `.env` and configure:
```bash
cp .env.example .env
```

3. Edit `.env` file with your Service Principal credentials:
```bash
AZURE_TENANT_ID=your-tenant-id
AZURE_CLIENT_ID=your-client-id  
AZURE_CLIENT_SECRET=your-client-secret
```

## Configuration

4. **Configure Azure Data Factory details in `.env` file:**
```bash
AZURE_SUBSCRIPTION_ID=your-subscription-id
AZURE_RESOURCE_GROUP_NAME=your-resource-group
AZURE_DATA_FACTORY_NAME=your-data-factory-name
```

5. **Test your authentication setup:**
```bash
python check_auth.py
```

This will verify your authentication and configuration before running the main analyzer.

## Usage

### Basic Analysis

```python
from src.adf_analyzer import ADFAnalyzer

# Initialize analyzer
analyzer = ADFAnalyzer()

# Get all pipelines with hierarchy
results = analyzer.analyze_all_pipelines()

# Export to Excel
analyzer.export_to_excel(results, 'adf_pipeline_analysis.xlsx')
```

### Command Line Interface

```bash
# Basic analysis with monitoring (default: last 7 days)
python main.py --subscription-id YOUR_SUBSCRIPTION_ID --resource-group YOUR_RG --factory-name YOUR_ADF

# Analysis without monitoring data (faster)
python main.py --no-monitoring

# Analysis with extended monitoring period
python main.py --monitoring-days 30

# Export in all formats
python main.py --format all
```

### Advanced Usage Options

```bash
python main.py [OPTIONS]

Options:
  --subscription-id TEXT        Azure subscription ID
  --resource-group TEXT         Resource group name  
  --factory-name TEXT           Data Factory name
  --output-dir TEXT            Output directory [default: output]
  --format [excel|csv|json|all] Output format [default: excel]
  --filename TEXT              Custom filename base
  --include-monitoring         Include monitoring data [default: True]
  --no-monitoring             Skip monitoring data for faster analysis
  --monitoring-days INTEGER    Days of monitoring data [default: 7]
  --verbose                   Enable detailed logging
```

## Output

The analysis provides comprehensive Excel workbook with the following sheets:

### **📋 Core Analysis Sheets**
1. **Summary**: High-level statistics and metrics
2. **Pipeline Overview**: Pipeline metadata and configurations  
3. **Pipeline Hierarchy**: Parent→Child relationships (e.g., `main→child1→child1.1`)
4. **Activities Detail**: Complete activity analysis with sources, targets, transformations
5. **Data Flow Analysis**: Source-to-target data lineage mapping

### **🔧 Infrastructure Sheets**
6. **Linked Services**: All connection configurations and types
7. **Triggers**: Schedule/event triggers with associated pipelines
8. **Datasets**: Schema information and linked service mappings
9. **Global Parameters**: Factory-level parameter configurations

### **📈 Monitoring Sheets** (when enabled)
10. **Pipeline Runs**: Execution history with start/end times, duration, status, parameters
11. **Trigger Runs**: Trigger execution details with timestamps and triggered pipelines

### **📊 Analysis Includes:**
- **Success/Failure Rates**: Complete execution statistics
- **Duration Analysis**: Runtime performance metrics  
- **Parameter Tracking**: All run-time parameter values
- **Error Analysis**: Failure messages and error details
- **Invoker Information**: Who/what triggered each execution

## Project Structure

```
ADF_API/
├── src/
│   ├── __init__.py
│   ├── adf_analyzer.py      # Main analyzer class
│   ├── pipeline_parser.py   # Pipeline JSON parsing
│   ├── hierarchy_builder.py # Pipeline hierarchy analysis
│   └── exporters.py         # Data export utilities
├── tests/
├── output/                  # Generated reports
├── .env.example
├── requirements.txt
└── main.py
```

## License

MIT License
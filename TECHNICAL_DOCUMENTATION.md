# Azure Data Factory Pipeline Analyzer - Technical Documentation

## Table of Contents
1. [Project Overview](#project-overview)
2. [Architecture](#architecture)
3. [System Requirements](#system-requirements)
4. [Installation & Setup](#installation--setup)
5. [Authentication Methods](#authentication-methods)
6. [Core Components](#core-components)
7. [Data Processing Flow](#data-processing-flow)
8. [Output Formats](#output-formats)
9. [Error Handling](#error-handling)
10. [Performance Considerations](#performance-considerations)
11. [Security](#security)
12. [API Reference](#api-reference)
13. [Configuration Reference](#configuration-reference)
14. [Troubleshooting](#troubleshooting)
15. [Development Guidelines](#development-guidelines)

## Project Overview

### Purpose
The Azure Data Factory Pipeline Analyzer is a Python-based tool designed to extract, analyze, and document Azure Data Factory (ADF) pipeline configurations. It provides comprehensive insights into pipeline hierarchies, activity relationships, data flows, and connected services.

### Key Features
- **Pipeline Extraction**: Retrieve all pipelines from specified ADF instances
- **Hierarchy Analysis**: Build parent→child pipeline relationships and execution flows
- **Activity Analysis**: Detailed parsing of all activity types and their configurations
- **Monitoring Data**: Pipeline runs, trigger runs, activity runs with status & timing details
- **Complete ADF Components**: Linked services, triggers, datasets, global parameters
- **Multi-format Export**: Excel, CSV, and JSON output formats
- **Flexible Authentication**: Support for Azure CLI, Service Principal, and Managed Identity
- **Comprehensive Reporting**: Multi-sheet Excel reports with formatted output

### Technology Stack
- **Language**: Python 3.8+
- **Azure SDK**: azure-mgmt-datafactory, azure-identity, azure-mgmt-resource
- **Data Processing**: pandas, networkx
- **Export**: openpyxl, csv, json
- **Configuration**: python-dotenv

## Architecture

### High-Level Architecture
```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Azure CLI     │    │ Service Principal│    │ Managed Identity│
│  Authentication │    │  Authentication  │    │ Authentication  │
└─────────┬───────┘    └─────────┬────────┘    └─────────┬───────┘
          │                      │                       │
          └──────────────────────┼───────────────────────┘
                                 │
                    ┌────────────▼─────────────┐
                    │    Authentication       │
                    │      Manager            │
                    └────────────┬─────────────┘
                                 │
                    ┌────────────▼─────────────┐
                    │     ADF Client           │
                    │   (Azure SDK)            │
                    └────────────┬─────────────┘
                                 │
        ┌────────────────────────┼────────────────────────┐
        │                       │                        │
┌───────▼────────┐    ┌─────────▼──────────┐    ┌──────▼───────┐
│ Pipeline Parser│    │ Hierarchy Builder  │    │   Exporter   │
│   Component    │    │    Component       │    │  Component   │
└───────┬────────┘    └─────────┬──────────┘    └──────┬───────┘
        │                       │                      │
        └───────────────────────┼──────────────────────┘
                                │
                    ┌───────────▼────────────┐
                    │    Output Files        │
                    │ (Excel/CSV/JSON)       │
                    └────────────────────────┘
```

### Component Architecture
```
src/
├── adf_analyzer.py      # Main orchestrator class with monitoring integration
├── pipeline_parser.py   # Pipeline JSON parsing logic
├── hierarchy_builder.py # Relationship and flow analysis
└── exporters.py        # Multi-format output generation
```

## System Requirements

### Minimum Requirements
- **Python**: 3.8 or higher
- **Memory**: 4GB RAM (for medium ADF instances)
- **Storage**: 500MB free space
- **Network**: Internet connectivity to Azure APIs

### Recommended Requirements
- **Python**: 3.10 or higher
- **Memory**: 8GB RAM (for large ADF instances)
- **Storage**: 2GB free space
- **Network**: Stable internet connection

### Azure Permissions Required
- **Data Factory Contributor** or **Data Factory Reader** role
- **Reader** role on the Resource Group (minimum)
- Access to Azure Resource Manager APIs

## Installation & Setup

### Prerequisites
1. Python 3.8+ installed
2. pip package manager
3. Azure CLI (optional, for CLI authentication)

### Installation Steps
```bash
# 1. Clone repository
git clone <repository-url>
cd ADF_API

# 2. Create virtual environment
python -m venv .venv

# 3. Activate virtual environment
.venv\Scripts\activate  # Windows
source .venv/bin/activate  # Linux/Mac

# 4. Install dependencies
pip install -r requirements.txt

# 5. Configure authentication (see Authentication Methods)
cp .env.example .env
# Edit .env with your configuration

# 6. Test setup
python check_auth.py

# 7. Run analyzer
python main.py
```

## Authentication Methods

### Method 1: Azure CLI Authentication (Recommended for Development)
```bash
# Login to Azure
az login

# Verify login
az account show

# Run analyzer (no additional configuration needed)
python main.py
```

**Pros:**
- Simple setup
- No credential management
- Uses your current Azure session

**Cons:**
- Requires Azure CLI installation
- Session expires
- Not suitable for automation

### Method 2: Service Principal Authentication (Recommended for Production)
```bash
# 1. Create Service Principal
az ad sp create-for-rbac --name "ADF-Pipeline-Analyzer" \
  --role "Data Factory Contributor" \
  --scopes "/subscriptions/{subscription-id}"

# 2. Configure .env file
AZURE_TENANT_ID=<tenant-id>
AZURE_CLIENT_ID=<client-id>
AZURE_CLIENT_SECRET=<client-secret>
```

**Pros:**
- No user interaction required
- Suitable for automation
- Long-term credentials
- Fine-grained permissions

**Cons:**
- More complex setup
- Credential management required
- Security considerations

### Method 3: Managed Identity (For Azure-hosted Applications)
Automatically used when running on Azure resources with Managed Identity enabled.

**Pros:**
- No credential management
- Highest security
- Azure-native solution

**Cons:**
- Only works on Azure resources
- Requires proper Azure configuration

## Core Components

### 1. ADFAnalyzer Class (`adf_analyzer.py`)
**Purpose**: Main orchestrator that coordinates all analysis operations.

**Key Methods:**
- `__init__()`: Initialize clients and authentication
- `_get_credential()`: Handle multi-method authentication
- `get_all_pipelines()`: Retrieve pipeline definitions from ADF
- `get_linked_services()`: Retrieve linked service configurations
- `get_triggers()`: Retrieve trigger configurations
- `get_datasets()`: Retrieve dataset configurations
- `get_global_parameters()`: Retrieve global parameter settings
- `get_pipeline_runs()`: Retrieve pipeline execution history
- `get_trigger_runs()`: Retrieve trigger execution history
- `get_activity_runs()`: Retrieve activity-level execution details
- `analyze_all_pipelines()`: Orchestrate complete analysis with monitoring data
- `export_to_excel()`: Export results to Excel format
- `export_to_csv()`: Export results to CSV format

**Authentication Flow:**
```python
def _get_credential(self):
    # Priority order:
    # 1. Service Principal (if configured)
    # 2. Azure CLI 
    # 3. Managed Identity
    # 4. Interactive Browser (fallback)
```

### 2. PipelineParser Class (`pipeline_parser.py`)
**Purpose**: Parse ADF pipeline JSON definitions and extract structured information.

**Key Methods:**
- `parse_pipeline()`: Main pipeline parsing entry point
- `_parse_activity()`: Parse individual activities by type
- `_parse_copy_activity()`: Extract copy activity details
- `_parse_execute_pipeline_activity()`: Handle pipeline execution activities
- `_parse_dataflow_activity()`: Process data flow activities
- `_extract_dependencies()`: Build activity dependency chains

**Supported Activity Types:**
- Copy Activities
- Execute Pipeline Activities
- Data Flow Activities
- Lookup Activities
- ForEach Activities
- If Condition Activities
- Wait Activities
- Web Activities
- Generic Activities (extensible)

### 3. HierarchyBuilder Class (`hierarchy_builder.py`)
**Purpose**: Build pipeline relationships and execution flow analysis.

**Key Methods:**
- `build_hierarchy()`: Main hierarchy building process
- `_build_pipeline_graph()`: Create pipeline relationship graph
- `_generate_hierarchy_paths()`: Generate textual hierarchy representations
- `_build_activity_graph()`: Create activity dependency graphs
- `_get_execution_order()`: Determine activity execution sequence

**Analysis Outputs:**
- Pipeline parent-child relationships
- Hierarchy path strings (e.g., "main→child1→child1.1")
- Activity execution order
- Parallel execution groups
- Circular dependency detection

### 4. Exporter Classes (`exporters.py`)
**Purpose**: Generate formatted output in multiple formats.

#### ExcelExporter Class
- Multi-sheet workbook generation
- Formatted headers and styling
- Auto-adjusted column widths
- Professional report layout

**Sheets Generated:**
- Summary: High-level statistics and overview
- Pipeline Overview: Pipeline metadata and details
- Pipeline Hierarchy: Parent-child relationship mappings
- Activities Detail: Comprehensive activity information
- Pipeline Runs: Execution history with status and timing
- Trigger Runs: Trigger execution details
- Activity Runs: Activity-level execution data
- Linked Services: Service configurations
- Triggers: Trigger configurations and schedules
- Datasets: Dataset definitions and properties
- Global Parameters: ADF global parameter settings

#### CSVExporter Class
- Multiple CSV file generation
- Normalized data structure
- Suitable for further data processing

## Data Processing Flow

### 1. Authentication Phase
```
Input: Configuration (.env or CLI)
Process: Credential validation and Azure client initialization
Output: Authenticated Azure clients
```

### 2. Data Extraction Phase
```
Input: Azure Data Factory instance
Process: 
  - Retrieve all pipeline definitions
  - Retrieve linked service configurations
  - Extract metadata and properties
Output: Raw pipeline and service data
```

### 3. Parsing Phase
```
Input: Raw ADF JSON definitions
Process:
  - Parse pipeline activities
  - Extract activity configurations
  - Identify relationships and dependencies
  - Normalize data structures
Output: Structured pipeline data
```

### 4. Analysis Phase
```
Input: Structured pipeline data
Process:
  - Build hierarchy relationships
  - Generate execution flows
  - Calculate statistics
  - Identify patterns and connections
Output: Analysis results with relationships
```

### 5. Export Phase
```
Input: Analysis results
Process:
  - Format data for output
  - Apply styling and structure
  - Generate multiple format files
Output: Excel/CSV/JSON reports
```

## Output Formats

### Excel Output (Default)
**File**: `adf_analysis_YYYYMMDD_HHMMSS.xlsx`

**Sheets:**
1. **Summary**: Overview statistics and metrics
2. **Pipeline Overview**: Basic pipeline information
3. **Pipeline Hierarchy**: Parent-child relationships
4. **Activities Detail**: Comprehensive activity analysis
5. **Data Flow Analysis**: Source-target mappings
6. **Linked Services**: Service configurations

**Features:**
- Professional formatting
- Sortable columns
- Auto-sized columns
- Color-coded headers

### CSV Output
**Files**: Multiple CSV files with normalized data
- `adf_analysis_YYYYMMDD_HHMMSS_pipeline_overview.csv`
- `adf_analysis_YYYYMMDD_HHMMSS_hierarchy.csv`
- `adf_analysis_YYYYMMDD_HHMMSS_activities.csv`
- `adf_analysis_YYYYMMDD_HHMMSS_pipeline_runs.csv`
- `adf_analysis_YYYYMMDD_HHMMSS_trigger_runs.csv`
- `adf_analysis_YYYYMMDD_HHMMSS_activity_runs.csv`
- `adf_analysis_YYYYMMDD_HHMMSS_linked_services.csv`
- `adf_analysis_YYYYMMDD_HHMMSS_triggers.csv`
- `adf_analysis_YYYYMMDD_HHMMSS_datasets.csv`
- `adf_analysis_YYYYMMDD_HHMMSS_global_parameters.csv`

### JSON Output
**File**: `adf_analysis_YYYYMMDD_HHMMSS.json`
- Complete structured data
- Suitable for programmatic processing
- Preserves all analysis metadata

## Error Handling

### Authentication Errors
```python
try:
    credential = self._get_credential()
except Exception as e:
    self.logger.error(f"Authentication failed: {str(e)}")
    # Provide specific guidance based on error type
```

**Common Issues:**
- Expired Azure CLI session → `az login`
- Invalid Service Principal credentials → Check `.env` configuration
- Insufficient permissions → Verify Azure RBAC roles

### API Errors
```python
try:
    pipelines = self.adf_client.pipelines.list_by_factory(...)
except ResourceNotFoundError:
    # Handle missing resources
except AuthenticationError:
    # Handle auth issues
except Exception as e:
    # Handle general API errors
```

### Data Processing Errors
- Invalid pipeline JSON → Log and continue with other pipelines
- Missing activity properties → Use default values
- Circular dependencies → Detection and warning

### Export Errors
- File permission issues → Clear error messages
- Disk space problems → Graceful degradation
- Invalid file paths → Automatic directory creation

## Performance Considerations

### Memory Usage
- **Small ADF instances** (< 50 pipelines): ~100MB RAM
- **Medium ADF instances** (50-200 pipelines): ~500MB RAM
- **Large ADF instances** (> 200 pipelines): ~1GB+ RAM

### Optimization Strategies
1. **Lazy Loading**: Load pipeline details only when needed
2. **Batch Processing**: Process pipelines in batches for large instances
3. **Caching**: Cache frequently accessed data
4. **Streaming**: Stream large datasets to disk

### Network Considerations
- **API Rate Limits**: Built-in retry logic with exponential backoff
- **Connection Pooling**: Reuse HTTP connections
- **Parallel Requests**: Limited concurrent API calls

## Security

### Credential Security
- **Environment Variables**: Sensitive data stored in `.env` (not committed)
- **Azure Key Vault**: Integration capability for production deployments
- **Least Privilege**: Minimal required permissions

### Data Security
- **No Data Storage**: Tool analyzes metadata only, no actual data processed
- **Temporary Files**: Cleaned up automatically
- **Audit Logging**: All operations logged for security review

### Network Security
- **HTTPS Only**: All Azure API communications encrypted
- **Certificate Validation**: Proper SSL/TLS validation
- **Proxy Support**: Corporate proxy compatibility

## API Reference

### ADFAnalyzer Class

#### Constructor
```python
def __init__(self, 
             subscription_id: Optional[str] = None,
             resource_group: Optional[str] = None, 
             factory_name: Optional[str] = None)
```

#### Methods
```python
def get_all_pipelines() -> List[Dict[str, Any]]
def get_linked_services() -> List[Dict[str, Any]]
def analyze_all_pipelines() -> Dict[str, Any]
def export_to_excel(results: Dict[str, Any], filename: str)
def export_to_csv(results: Dict[str, Any], output_dir: str, base_filename: str)
```

### Command Line Interface
```bash
python main.py [OPTIONS]

Options:
  --subscription-id TEXT    Azure subscription ID
  --resource-group TEXT     Resource group name
  --factory-name TEXT       Data Factory name
  --output-dir TEXT         Output directory [default: output]
  --format [excel|csv|json|all]  Output format [default: excel]
  --filename TEXT           Base filename
  --monitoring-days INT     Number of days of monitoring data [default: 30]
  --no-monitoring          Skip monitoring data collection
  --verbose                 Enable verbose logging
  --help                    Show help message
```

## Configuration Reference

### Environment Variables (.env)
```bash
# Required: Azure Configuration
AZURE_SUBSCRIPTION_ID=<subscription-guid>
AZURE_RESOURCE_GROUP_NAME=<resource-group-name>
AZURE_DATA_FACTORY_NAME=<data-factory-name>

# Optional: Service Principal Authentication
AZURE_TENANT_ID=<tenant-guid>
AZURE_CLIENT_ID=<client-guid>
AZURE_CLIENT_SECRET=<client-secret>

# Optional: Output Configuration
OUTPUT_DIRECTORY=output
EXPORT_FORMAT=xlsx
```

### Logging Configuration
- **Default Level**: INFO
- **Verbose Mode**: DEBUG (use `--verbose` flag)
- **Log Format**: `%(asctime)s - %(name)s - %(levelname)s - %(message)s`

## Troubleshooting

### Common Issues and Solutions

#### 1. Authentication Failures
**Issue**: "Authentication failed" error
**Solutions**:
- Verify Azure CLI login: `az account show`
- Check Service Principal credentials in `.env`
- Verify Azure permissions: Data Factory Reader/Contributor

#### 2. Permission Errors
**Issue**: "Access denied" or "Forbidden" errors
**Solutions**:
- Check Azure RBAC roles
- Verify subscription access
- Ensure Data Factory permissions

#### 3. Network Issues
**Issue**: Connection timeouts or network errors
**Solutions**:
- Check internet connectivity
- Verify corporate proxy settings
- Test Azure connectivity: `az account list`

#### 4. Large Dataset Issues
**Issue**: Out of memory or performance problems
**Solutions**:
- Increase available RAM
- Process smaller ADF instances first
- Use CSV output format for large datasets

#### 5. Output File Issues
**Issue**: Cannot create output files
**Solutions**:
- Check file permissions
- Verify output directory exists
- Ensure sufficient disk space

### Debug Mode
Enable verbose logging for detailed troubleshooting:
```bash
python main.py --verbose
```

### Testing Authentication
Use the built-in authentication tester:
```bash
python check_auth.py
```

## Development Guidelines

### Code Structure
- **Modular Design**: Separate concerns into focused classes
- **Error Handling**: Comprehensive try-catch blocks
- **Logging**: Detailed logging at appropriate levels
- **Documentation**: Docstrings for all public methods

### Adding New Activity Types
1. Add parsing logic to `PipelineParser._parse_activity()`
2. Create specific parser method (e.g., `_parse_custom_activity()`)
3. Update output schemas in `exporters.py`
4. Add tests for new functionality

### Extending Export Formats
1. Create new exporter class in `exporters.py`
2. Implement required export methods
3. Update main CLI to support new format
4. Add format-specific configuration options

### Testing
```bash
# Unit tests
python -m pytest tests/

# Integration tests
python check_auth.py
python main.py --help

# Manual testing
python main.py --verbose
```

### Contributing
1. Fork repository
2. Create feature branch
3. Implement changes with tests
4. Update documentation
5. Submit pull request

---

## Appendix

### Supported Azure Data Factory Activity Types
- Copy Activity
- Data Flow Activity
- Execute Pipeline Activity
- Lookup Activity
- Get Metadata Activity
- ForEach Activity
- If Condition Activity
- Until Activity
- Wait Activity
- Web Activity
- Azure Function Activity
- Stored Procedure Activity
- Custom Activity
- HDInsight Activities
- Machine Learning Activities

### Azure SDK Dependencies
```
azure-identity>=1.15.0
azure-mgmt-datafactory>=2.2.0
azure-mgmt-resource>=23.0.0
azure-common>=1.1.28
```

### Output Schema Examples
Refer to sample output files in the `/samples` directory for detailed schema information.

---

**Document Version**: 1.0  
**Last Updated**: October 2025  
**Maintainer**: Azure Data Engineering Team
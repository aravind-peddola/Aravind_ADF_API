# Azure Data Factory Pipeline Analyzer

A Python tool for comprehensive analysis of Azure Data Factory pipelines, providing detailed hierarchical information, activity types, source/target details, and linked service connections.

## Features

- Extract all ADF pipelines from Azure subscription
- Analyze pipeline hierarchies and dependencies
- Detailed activity type analysis
- Source and target mapping for copy activities
- Transformation details for data flows
- Connected linked services identification
- Export results to Excel and CSV formats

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
python main.py --subscription-id YOUR_SUBSCRIPTION_ID --resource-group YOUR_RG --factory-name YOUR_ADF
```

## Output

The analysis provides:

1. **Pipeline Hierarchy**: Parent->Child relationships
2. **Activity Details**: Type, configuration, dependencies
3. **Data Sources**: Input datasets and linked services
4. **Data Targets**: Output datasets and destinations
5. **Transformations**: Data flow and copy activity transformations
6. **Linked Services**: All connected services and their types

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
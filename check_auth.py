"""
Authentication Test Script
Test your Azure authentication setup before running the full analysis
"""

import os
import sys
from dotenv import load_dotenv
from azure.identity import DefaultAzureCredential, ClientSecretCredential
from azure.mgmt.resource import ResourceManagementClient

def check_azure_cli():
    """Check if Azure CLI is available and logged in"""
    try:
        import subprocess
        result = subprocess.run(['az', 'account', 'show'], 
                              capture_output=True, text=True, timeout=10)
        
        if result.returncode == 0:
            print("✅ Azure CLI: Logged in successfully")
            # Parse account info
            import json
            account_info = json.loads(result.stdout)
            print(f"   Account: {account_info.get('user', {}).get('name', 'Unknown')}")
            print(f"   Subscription: {account_info.get('name', 'Unknown')}")
            return True
        else:
            print("❌ Azure CLI: Not logged in")
            print("   Run 'az login' to authenticate")
            return False
            
    except (subprocess.TimeoutExpired, FileNotFoundError, Exception) as e:
        print(f"❌ Azure CLI: Not available ({str(e)})")
        print("   Install Azure CLI: https://docs.microsoft.com/en-us/cli/azure/install-azure-cli")
        return False

def check_service_principal():
    """Check if Service Principal credentials are configured"""
    load_dotenv()
    
    client_id = os.getenv('AZURE_CLIENT_ID')
    client_secret = os.getenv('AZURE_CLIENT_SECRET')
    tenant_id = os.getenv('AZURE_TENANT_ID')
    
    if client_id and client_secret and tenant_id:
        print("✅ Service Principal: Credentials found in environment")
        print(f"   Client ID: {client_id[:8]}...")
        print(f"   Tenant ID: {tenant_id[:8]}...")
        
        # Test the credentials
        try:
            credential = ClientSecretCredential(
                tenant_id=tenant_id,
                client_id=client_id,
                client_secret=client_secret
            )
            
            # Try to get a token
            token = credential.get_token("https://management.azure.com/.default")
            print("✅ Service Principal: Authentication successful")
            return True
            
        except Exception as e:
            print(f"❌ Service Principal: Authentication failed - {str(e)}")
            return False
    else:
        print("⚠️  Service Principal: Credentials not configured")
        missing = []
        if not client_id: missing.append("AZURE_CLIENT_ID")
        if not client_secret: missing.append("AZURE_CLIENT_SECRET")  
        if not tenant_id: missing.append("AZURE_TENANT_ID")
        print(f"   Missing: {', '.join(missing)}")
        return False

def check_adf_config():
    """Check if ADF configuration is present"""
    load_dotenv()
    
    subscription_id = os.getenv('AZURE_SUBSCRIPTION_ID')
    resource_group = os.getenv('AZURE_RESOURCE_GROUP_NAME')
    factory_name = os.getenv('AZURE_DATA_FACTORY_NAME')
    
    print("\n📋 Azure Data Factory Configuration:")
    
    missing = []
    if subscription_id:
        print(f"✅ Subscription ID: {subscription_id[:8]}...")
    else:
        print("❌ Subscription ID: Not configured")
        missing.append("AZURE_SUBSCRIPTION_ID")
    
    if resource_group:
        print(f"✅ Resource Group: {resource_group}")
    else:
        print("❌ Resource Group: Not configured")
        missing.append("AZURE_RESOURCE_GROUP_NAME")
    
    if factory_name:
        print(f"✅ Data Factory: {factory_name}")
    else:
        print("❌ Data Factory: Not configured")
        missing.append("AZURE_DATA_FACTORY_NAME")
    
    if missing:
        print(f"⚠️  Missing configuration: {', '.join(missing)}")
        return False
    
    return True

def test_azure_connection():
    """Test actual connection to Azure"""
    load_dotenv()
    
    print("\n🔍 Testing Azure Connection...")
    
    try:
        # Try to connect with available credentials
        credential = DefaultAzureCredential()
        subscription_id = os.getenv('AZURE_SUBSCRIPTION_ID')
        
        if not subscription_id:
            print("❌ Cannot test connection: AZURE_SUBSCRIPTION_ID not configured")
            return False
        
        # Test with Resource Management Client
        resource_client = ResourceManagementClient(credential, subscription_id)
        
        # Try to list resource groups (this will test authentication)
        rgs = list(resource_client.resource_groups.list())
        print(f"✅ Azure Connection: Success! Found {len(rgs)} resource groups")
        
        return True
        
    except Exception as e:
        print(f"❌ Azure Connection: Failed - {str(e)}")
        return False

def main():
    """Main authentication check"""
    print("🔐 Azure Data Factory Analyzer - Authentication Check")
    print("=" * 60)
    
    # Check .env file
    if os.path.exists('.env'):
        print("✅ Configuration file (.env) found")
    else:
        print("⚠️  Configuration file (.env) not found")
        print("   Copy .env.example to .env and configure your settings")
    
    print("\n🔍 Checking Authentication Methods:")
    print("-" * 40)
    
    # Check Azure CLI
    cli_ok = check_azure_cli()
    
    # Check Service Principal
    sp_ok = check_service_principal()
    
    # Check ADF configuration
    config_ok = check_adf_config()
    
    # Test connection if we have at least one auth method and config
    if (cli_ok or sp_ok) and config_ok:
        connection_ok = test_azure_connection()
    else:
        connection_ok = False
        print("\n⚠️  Skipping connection test - authentication or configuration incomplete")
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 SUMMARY:")
    
    if connection_ok:
        print("🎉 All checks passed! You're ready to run the ADF analyzer.")
        print("\nTo run the analyzer:")
        print("   python main.py")
    else:
        print("⚠️  Setup incomplete. Please address the issues above.")
        print("\nQuick fixes:")
        if not (cli_ok or sp_ok):
            print("• For Azure CLI: Run 'az login'")
            print("• For Service Principal: Configure credentials in .env file")
        if not config_ok:
            print("• Configure your Azure Data Factory details in .env file")
    
    return 0 if connection_ok else 1

if __name__ == "__main__":
    sys.exit(main())
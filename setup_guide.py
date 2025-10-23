"""
Quick Setup Guide for ADF Pipeline Analyzer
Interactive setup helper
"""

import os
import sys

def print_banner():
    print("🚀 Azure Data Factory Pipeline Analyzer - Setup Guide")
    print("=" * 60)

def main():
    print_banner()
    
    print("Choose your authentication method:\n")
    print("1. Azure CLI (Recommended for development)")
    print("   • Simple and quick")
    print("   • Uses your current Azure login")
    print("   • Run: az login")
    
    print("\n2. Service Principal (Recommended for automation)")  
    print("   • More secure for production")
    print("   • Requires creating credentials")
    print("   • Configure in .env file")
    
    print("\n" + "-" * 60)
    
    while True:
        choice = input("Select option (1 or 2): ").strip()
        
        if choice == "1":
            print("\n🔧 Azure CLI Setup:")
            print("1. Install Azure CLI if not already installed")
            print("2. Run: az login")
            print("3. Configure your .env file with ADF details")
            print("4. Run: python check_auth.py")
            print("5. Run: python main.py")
            break
            
        elif choice == "2":
            print("\n🔧 Service Principal Setup:")
            print("1. Run: az ad sp create-for-rbac --name 'ADF-Analyzer' --role 'Data Factory Contributor' --scopes '/subscriptions/YOUR_SUB_ID'")
            print("2. Copy the output values to your .env file:")
            print("   • AZURE_TENANT_ID")
            print("   • AZURE_CLIENT_ID") 
            print("   • AZURE_CLIENT_SECRET")
            print("3. Configure other ADF details in .env")
            print("4. Run: python check_auth.py")
            print("5. Run: python main.py")
            break
            
        else:
            print("Please enter 1 or 2")
    
    print(f"\n📁 Your .env file location: {os.path.abspath('.env')}")
    print("\n🔍 Test your setup anytime with: python check_auth.py")
    print("✨ Ready to analyze! Run: python main.py")

if __name__ == "__main__":
    main()
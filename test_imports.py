#!/usr/bin/env python
"""
Test script to verify all imports are working correctly
"""

import sys
import importlib
from pathlib import Path

def test_imports():
    """Test all module imports"""
    
    # Core modules that should work
    core_modules = [
        'data.alpha_vantage_client',
        'data.news_client',
        'data.data_processor',
        'analysis.technical_analysis',
        'analysis.fundamental_analysis',
        'config.settings',
        'utils.logger',
        'utils.helpers',
    ]
    
    # Optional modules (may require additional packages)
    optional_modules = [
        'backtest.backtester',  # Requires yfinance
        'tools.agent_builder',  # Requires langchain
        'rag.rag_config',       # Requires raganything
    ]
    
    print("=" * 60)
    print("Testing Core Module Imports")
    print("=" * 60)
    
    all_core_pass = True
    for module in core_modules:
        try:
            importlib.import_module(module)
            print(f"✓ {module}")
        except Exception as e:
            print(f"✗ {module}: {str(e)[:100]}")
            all_core_pass = False
    
    print("\n" + "=" * 60)
    print("Testing Optional Module Imports")
    print("=" * 60)
    
    for module in optional_modules:
        try:
            importlib.import_module(module)
            print(f"✓ {module}")
        except Exception as e:
            print(f"⚠ {module}: {str(e)[:100]}")
            print(f"  (This is optional and may not be needed for basic functionality)")
    
    print("\n" + "=" * 60)
    print("Testing Main App Import")
    print("=" * 60)
    
    # Try to import the main app (not run it)
    try:
        # Set up minimal Streamlit state to avoid warnings
        import streamlit as st
        print("✓ Streamlit imported successfully")
        
        # Test the corrected import
        from data.alpha_vantage_client import AlphaVantageClient
        print("✓ AlphaVantageClient import fixed successfully")
        
    except Exception as e:
        print(f"✗ Main app imports: {str(e)}")
        all_core_pass = False
    
    print("\n" + "=" * 60)
    if all_core_pass:
        print("✅ SUCCESS: All core imports are working correctly!")
        print("The main import error has been fixed.")
        print("\nTo run the application, use:")
        print("  streamlit run app.py")
    else:
        print("⚠️  Some core modules have issues. Please check the errors above.")
    print("=" * 60)

if __name__ == "__main__":
    test_imports()

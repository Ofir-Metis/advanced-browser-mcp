#!/usr/bin/env python3
"""Setup script for Advanced Browser MCP."""

import os
import sys
from pathlib import Path

# Ensure src directory is in Python path for development
project_root = Path(__file__).parent
src_path = project_root / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

def main():
    """Run development setup."""
    print("🚀 Setting up Advanced Browser MCP for development...")
    
    # Create necessary directories
    directories = [
        "screenshots",
        "videos", 
        "test-results",
        "baseline-images",
        "models",
        "logs"
    ]
    
    for directory in directories:
        dir_path = project_root / directory
        dir_path.mkdir(exist_ok=True)
        print(f"✓ Created directory: {directory}")
    
    # Create basic config file
    config_path = project_root / "config.json"
    if not config_path.exists():
        config_content = '''{
    "browser": {
        "headless": false,
        "timeout": 30000,
        "viewport": {
            "width": 1280,
            "height": 720
        }
    },
    "visual": {
        "similarity_threshold": 0.95,
        "noise_filter": true,
        "baseline_auto_update": false
    },
    "performance": {
        "budget_lcp": 2500,
        "budget_inp": 200,
        "budget_cls": 0.1
    },
    "accessibility": {
        "wcag_level": "AA",
        "simulate_screen_reader": true
    }
}'''
        config_path.write_text(config_content)
        print("✓ Created config.json")
    
    print("\n🎉 Setup complete!")
    print("\nNext steps:")
    print("1. Install dependencies: pip install -r requirements.txt")
    print("2. Install browsers: playwright install chromium")
    print("3. Run tests: pytest tests/")
    print("4. Start server: python -m advanced_browser_mcp.server")

if __name__ == "__main__":
    main()
#!/usr/bin/env python
"""
启动脚本 - Stock Analysis Assistant
"""

import os
import sys
import subprocess
from pathlib import Path

def check_environment():
    """检查环境配置"""
    print("🔍 检查环境配置...")
    
    # 检查 .env 文件
    env_file = Path(".env")
    if not env_file.exists():
        print("❌ 错误: 未找到 .env 文件")
        print("请创建 .env 文件并配置以下 API 密钥:")
        print("  - ALPHA_VANTAGE_API_KEY")
        print("  - NEWS_API_KEY")
        print("  - OPENAI_API_KEY (可选)")
        return False
    
    # 检查必要的 API 密钥
    from dotenv import load_dotenv
    load_dotenv()
    
    required_keys = {
        "ALPHA_VANTAGE_API_KEY": "Alpha Vantage (股票数据)",
        "NEWS_API_KEY": "News API (新闻数据)",
    }
    
    missing_keys = []
    for key, desc in required_keys.items():
        if not os.getenv(key):
            missing_keys.append(f"  - {key}: {desc}")
    
    if missing_keys:
        print("❌ 错误: 缺少以下 API 密钥:")
        for key in missing_keys:
            print(key)
        return False
    
    print("✅ 环境配置检查通过")
    return True

def check_imports():
    """检查核心模块导入"""
    print("\n🔍 检查模块导入...")
    
    try:
        from data.alpha_vantage_client import AlphaVantageClient
        from data.news_client import NewsAPIClient
        from analysis.technical_analysis import TechnicalAnalyzer
        from analysis.fundamental_analysis import FundamentalAnalyzer
        print("✅ 核心模块导入成功")
        return True
    except ImportError as e:
        print(f"❌ 模块导入错误: {e}")
        return False

def start_app():
    """启动应用"""
    print("\n🚀 启动 Stock Analysis Assistant...")
    print("=" * 60)
    print("应用将在浏览器中打开")
    print("如果没有自动打开，请访问: http://localhost:8501")
    print("按 Ctrl+C 停止应用")
    print("=" * 60)
    
    try:
        subprocess.run(["streamlit", "run", "app.py"])
    except KeyboardInterrupt:
        print("\n\n👋 应用已停止")
    except Exception as e:
        print(f"\n❌ 启动失败: {e}")
        print("请尝试手动运行: streamlit run app.py")

def main():
    print("=" * 60)
    print("📈 Stock Analysis Assistant - 股票分析助手")
    print("=" * 60)
    
    # 检查环境
    if not check_environment():
        print("\n请修复上述问题后重试")
        sys.exit(1)
    
    # 检查导入
    if not check_imports():
        print("\n模块导入存在问题，但应用可能仍可运行")
        response = input("\n是否继续启动? (y/n): ")
        if response.lower() != 'y':
            sys.exit(1)
    
    # 启动应用
    start_app()

if __name__ == "__main__":
    main()

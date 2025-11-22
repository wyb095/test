#!/usr/bin/env python
# main.py
"""
智能股票分析助手 - 主启动脚本
"""

import os
import sys
import subprocess
from pathlib import Path
from typing import Optional

def check_environment():
    """检查环境配置"""
    print("🔍 检查环境配置...")
    
    # 检查Python版本
    python_version = sys.version_info
    if python_version.major < 3 or python_version.minor < 8:
        print("❌ Python版本需要3.8或更高")
        return False
    print(f"✅ Python版本: {python_version.major}.{python_version.minor}.{python_version.micro}")
    
    # 检查.env文件
    env_path = Path(".env")
    if not env_path.exists():
        print("❌ 缺少.env文件")
        create_env_template()
        return False
    print("✅ .env文件存在")
    
    # 检查必要的API密钥
    from dotenv import load_dotenv
    load_dotenv()
    
    required_keys = ["OPENAI_API_KEY", "ALPHA_VANTAGE_API_KEY", "NEWS_API_KEY"]
    missing_keys = []
    
    for key in required_keys:
        if not os.getenv(key):
            missing_keys.append(key)
    
    if missing_keys:
        print(f"❌ 缺少API密钥: {', '.join(missing_keys)}")
        print("请在.env文件中配置所有必要的API密钥")
        return False
    
    print("✅ 所有API密钥已配置")
    return True

def create_env_template():
    """创建.env模板文件"""
    template = """# API配置
# OpenAI API密钥 (必需)
OPENAI_API_KEY=your_openai_api_key_here

# OpenAI Base URL (可选，默认为官方API)
OPENAI_BASE_URL=https://api.openai.com/v1

# Alpha Vantage API密钥 (必需)
# 获取地址: https://www.alphavantage.co/support/#api-key
ALPHA_VANTAGE_API_KEY=your_alpha_vantage_key_here

# News API密钥 (必需)
# 获取地址: https://newsapi.org/register
NEWS_API_KEY=your_news_api_key_here

# RAG配置
RAG_WORKING_DIR=./rag_storage
OUTPUT_DIR=./output
PARSER=mineru
PARSE_METHOD=auto

# 模型配置
LLM_MODEL=gpt-4o-mini
VISION_MODEL=gpt-4o
EMBEDDING_MODEL=text-embedding-3-large

# 缓存配置
CACHE_ENABLED=true
CACHE_TTL=3600
"""
    
    with open(".env", "w") as f:
        f.write(template)
    
    print("📝 已创建.env模板文件，请填写API密钥后重新运行")

def install_dependencies():
    """安装依赖"""
    print("\n📦 安装项目依赖...")
    
    try:
        # 升级pip
        subprocess.check_call([sys.executable, "-m", "pip", "install", "--upgrade", "pip"])
        
        # 安装requirements
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        
        print("✅ 依赖安装完成")
        return True
    except subprocess.CalledProcessError:
        print("❌ 依赖安装失败，请手动运行: pip install -r requirements.txt")
        return False

def create_directories():
    """创建必要的目录"""
    print("\n📁 创建项目目录...")
    
    directories = [
        "data_storage/market_data",
        "data_storage/news_data",
        "data_storage/reports",
        "rag_storage/documents",
        "rag_storage/indexes",
        "logs",
        "output"
    ]
    
    for dir_path in directories:
        Path(dir_path).mkdir(parents=True, exist_ok=True)
    
    print("✅ 目录创建完成")

def run_tests():
    """运行测试"""
    print("\n🧪 运行系统测试...")
    
    test_modules = [
        "config.settings",
        "data.alpha_vantage_client",
        "data.news_client"
    ]
    
    for module in test_modules:
        try:
            __import__(module)
            print(f"✅ {module} 加载成功")
        except ImportError as e:
            print(f"❌ {module} 加载失败: {e}")
            return False
        except Exception as e:
            print(f"⚠️ {module} 配置问题: {e}")
    
    return True

def launch_app(mode: str = "web"):
    """启动应用"""
    
    if mode == "web":
        print("\n🚀 启动Streamlit Web应用...")
        print("浏览器将自动打开，如果没有，请访问: http://localhost:8501")
        subprocess.run([sys.executable, "-m", "streamlit", "run", "app.py"])
    
    elif mode == "cli":
        print("\n🚀 启动命令行界面...")
        from tools.agent_builder import StockAnalysisAgent
        import asyncio
        
        agent = StockAnalysisAgent()
        
        print("\n智能股票分析助手 CLI")
        print("输入 'quit' 退出，'help' 获取帮助")
        print("-" * 50)
        
        async def cli_loop():
            while True:
                user_input = input("\n💬 您: ")
                
                if user_input.lower() == 'quit':
                    print("👋 再见！")
                    break
                elif user_input.lower() == 'help':
                    print("""
可用命令:
- 输入股票代码分析，如: "分析AAPL"
- 询问技术分析: "AAPL的技术面如何？"
- 询问基本面: "AAPL的财务状况怎么样？"
- 获取新闻: "AAPL最近有什么新闻？"
- 投资建议: "给我AAPL的投资建议"
                    """)
                else:
                    print("\n🤖 助手: 正在分析...")
                    result = await agent.analyze(user_input)
                    if result["success"]:
                        print(f"\n🤖 助手: {result['response']}")
                    else:
                        print(f"\n❌ 错误: {result['error']}")
        
        asyncio.run(cli_loop())
    
    elif mode == "test":
        print("\n🧪 运行完整测试套件...")
        test_all_modules()

def test_all_modules():
    """测试所有模块"""
    import asyncio
    
    async def run_all_tests():
        print("\n1. 测试Alpha Vantage数据获取...")
        try:
            from data.alpha_vantage_client import test_alpha_vantage
            await test_alpha_vantage()
            print("✅ Alpha Vantage测试通过")
        except Exception as e:
            print(f"❌ Alpha Vantage测试失败: {e}")
        
        print("\n2. 测试News API...")
        try:
            from data.news_client import test_news_api
            await test_news_api()
            print("✅ News API测试通过")
        except Exception as e:
            print(f"❌ News API测试失败: {e}")
        
        print("\n3. 测试技术分析...")
        try:
            from analysis.technical_analysis import TechnicalAnalyzer
            analyzer = TechnicalAnalyzer()
            result = await analyzer.analyze("AAPL")
            print(f"✅ 技术分析测试通过 - RSI: {result['indicators']['RSI']:.2f}")
        except Exception as e:
            print(f"❌ 技术分析测试失败: {e}")
        
        print("\n4. 测试回测系统...")
        try:
            from backtest.backtester import test_backtester
            test_backtester()
            print("✅ 回测系统测试通过")
        except Exception as e:
            print(f"❌ 回测系统测试失败: {e}")
    
    asyncio.run(run_all_tests())

def main():
    """主函数"""
    print("""
╔══════════════════════════════════════════╗
║     智能股票分析助手 - Stock AI Assistant   ║
║         Powered by RAG-Anything & LangChain     ║
╚══════════════════════════════════════════╝
    """)
    
    # 解析命令行参数
    import argparse
    parser = argparse.ArgumentParser(description="智能股票分析助手")
    parser.add_argument(
        "--mode",
        choices=["web", "cli", "test", "setup"],
        default="web",
        help="运行模式: web(Web界面), cli(命令行), test(测试), setup(安装)"
    )
    parser.add_argument(
        "--skip-check",
        action="store_true",
        help="跳过环境检查"
    )
    args = parser.parse_args()
    
    # 安装模式
    if args.mode == "setup":
        print("🔧 开始设置项目...")
        
        # 创建目录
        create_directories()
        
        # 检查环境
        if not check_environment():
            print("\n⚠️ 请配置好环境后重新运行")
            sys.exit(1)
        
        # 安装依赖
        if not install_dependencies():
            print("\n⚠️ 依赖安装失败，请手动安装后重试")
            sys.exit(1)
        
        print("\n✅ 项目设置完成！")
        print("运行以下命令启动应用:")
        print("  python main.py        # Web界面")
        print("  python main.py --mode cli  # 命令行")
        sys.exit(0)
    
    # 检查环境（除非跳过）
    if not args.skip_check:
        if not check_environment():
            print("\n⚠️ 环境检查未通过")
            print("运行 'python main.py --mode setup' 进行初始设置")
            sys.exit(1)
        
        # 创建目录
        create_directories()
    
    # 启动应用
    launch_app(args.mode)

if __name__ == "__main__":
    main()

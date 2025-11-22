# 智能股票分析助手 - Stock AI Assistant

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8%2B-blue" alt="Python">
  <img src="https://img.shields.io/badge/LangChain-Latest-green" alt="LangChain">
  <img src="https://img.shields.io/badge/RAG--Anything-Integrated-orange" alt="RAG-Anything">
  <img src="https://img.shields.io/badge/License-MIT-yellow" alt="License">
</p>

一个基于大语言模型的智能股票分析系统，集成RAG-Anything框架，提供全方位的投资决策支持。

## 🌟 功能特点

### 核心功能
- 📈 **实时市场数据**: 通过Alpha Vantage API获取股票价格、成交量等数据
- 🔧 **技术分析**: 20+ 技术指标计算（RSI、MACD、布林带等）
- 📊 **基本面分析**: 财务比率、估值指标、财务健康度评估
- 📰 **新闻情感分析**: 实时新闻获取和市场情感分析
- 🤖 **AI智能助手**: 基于LangChain的智能对话分析
- 📋 **报告生成**: 自动生成综合分析报告
- 🔄 **策略回测**: 基于Backtrader的策略验证系统

### 技术亮点
- 🚀 **RAG-Anything集成**: 处理财报PDF、图表、表格等多模态数据
- 🧠 **LangChain Agent**: 智能工具调用和推理
- 📊 **Streamlit界面**: 美观的Web交互界面
- ⚡ **异步处理**: 高效的数据获取和处理
- 💾 **智能缓存**: 减少API调用，提升响应速度

## 📋 项目结构

```
stock-analysis-assistant/
│
├── 📁 config/              # 配置文件
│   ├── settings.py         # 全局配置
│   └── rag_config.py       # RAG配置
│
├── 📁 data/                # 数据获取
│   ├── alpha_vantage_client.py
│   ├── news_client.py
│   └── data_processor.py
│
├── 📁 analysis/            # 分析模块
│   ├── technical_analysis.py
│   ├── fundamental_analysis.py
│   └── sentiment_analysis.py
│
├── 📁 tools/               # LangChain工具
│   └── agent_builder.py
│
├── 📁 backtest/            # 回测系统
│   └── backtester.py
│
├── 📁 rag_storage/         # RAG知识库
├── 📁 data_storage/        # 数据存储
│
├── 📄 app.py               # Streamlit主应用
├── 📄 main.py              # 启动脚本
├── 📄 requirements.txt     # 依赖列表
└── 📄 .env                 # 环境变量
```

## 🚀 快速开始

### 1. 克隆项目
```bash
git clone https://github.com/yourusername/stock-analysis-assistant.git
cd stock-analysis-assistant
```

### 2. 创建虚拟环境
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Mac/Linux
source venv/bin/activate
```

### 3. 安装依赖
```bash
pip install -r requirements.txt
```

### 4. 配置API密钥

创建`.env`文件并填入你的API密钥：

```env
# OpenAI API
OPENAI_API_KEY=your_openai_api_key_here

# Alpha Vantage API (获取: https://www.alphavantage.co/support/#api-key)
ALPHA_VANTAGE_API_KEY=your_alpha_vantage_key_here

# News API (获取: https://newsapi.org/register)
NEWS_API_KEY=your_news_api_key_here
```

### 5. 初始化项目
```bash
python main.py --mode setup
```

### 6. 启动应用

#### Web界面（推荐）
```bash
python main.py
# 或
streamlit run app.py
```
访问 http://localhost:8501

#### 命令行界面
```bash
python main.py --mode cli
```

#### 运行测试
```bash
python main.py --mode test
```

## 💻 使用示例

### Web界面操作

1. **选择股票**: 在侧边栏选择或输入股票代码
2. **市场数据**: 查看实时价格、K线图、成交量
3. **技术分析**: 点击"运行技术分析"查看技术指标
4. **基本面分析**: 查看财务比率、估值指标
5. **新闻情感**: 获取最新新闻和市场情感
6. **AI助手**: 向AI提问任何股票相关问题
7. **生成报告**: 一键生成综合分析报告

### Python代码示例

```python
import asyncio
from analysis.technical_analysis import TechnicalAnalyzer
from analysis.fundamental_analysis import FundamentalAnalyzer

async def analyze_stock(symbol):
    # 技术分析
    tech_analyzer = TechnicalAnalyzer()
    tech_result = await tech_analyzer.analyze(symbol)
    
    # 基本面分析
    fund_analyzer = FundamentalAnalyzer()
    fund_result = await fund_analyzer.analyze(symbol)
    
    print(f"{symbol} 分析结果:")
    print(f"RSI: {tech_result['indicators']['RSI']:.2f}")
    print(f"PE比率: {fund_result['valuation']['PE_ratio']:.2f}")
    print(f"投资建议: {fund_result['recommendation']['action']}")

# 运行分析
asyncio.run(analyze_stock("AAPL"))
```

### 策略回测示例

```python
from backtest.backtester import Backtester, TechnicalStrategy

# 创建回测器
backtester = Backtester()

# 运行回测
result = backtester.run_backtest(
    symbol="AAPL",
    strategy_class=TechnicalStrategy,
    start_date="2023-01-01",
    end_date="2024-01-01",
    initial_cash=100000
)

print(f"总收益率: {result['total_return']:.2f}%")
print(f"夏普比率: {result['sharpe_ratio']:.2f}")
print(f"最大回撤: {result['max_drawdown']:.2f}%")
```

## 📊 支持的分析指标

### 技术指标
- RSI (相对强弱指数)
- MACD (移动平均收敛散度)
- Bollinger Bands (布林带)
- SMA/EMA (简单/指数移动平均)
- Stochastic (随机指标)
- ADX (平均趋向指数)
- ATR (真实波幅均值)
- Volume Analysis (成交量分析)

### 基本面指标
- P/E Ratio (市盈率)
- P/B Ratio (市净率)
- ROE/ROA (股东/资产回报率)
- Debt-to-Equity (负债权益比)
- Current/Quick Ratio (流动/速动比率)
- Profit Margins (利润率)

## 🛠️ 配置说明

### 模型配置
编辑`config/settings.py`修改默认模型：
```python
LLM_MODEL = "gpt-4o-mini"  # 或 gpt-4, gpt-3.5-turbo
EMBEDDING_MODEL = "text-embedding-3-large"
```

### 缓存配置
```python
CACHE_ENABLED = True  # 启用缓存
CACHE_TTL = 3600     # 缓存时间（秒）
```

### API限流
```python
ALPHA_VANTAGE_RATE_LIMIT = 5  # 每分钟请求数
NEWS_API_RATE_LIMIT = 500     # 每天请求数
```

## 🔧 故障排除

### 常见问题

1. **API限制错误**
   - 确保未超过API调用限制
   - 检查缓存是否正常工作
   - 考虑升级API计划

2. **内存不足**
   - 减小批处理大小
   - 启用流式处理
   - 增加系统内存

3. **依赖安装失败**
   - 确保Python版本≥3.8
   - 尝试单独安装问题依赖
   - 检查网络连接

4. **数据获取失败**
   - 验证API密钥是否正确
   - 检查网络连接
   - 确认股票代码正确

## 📈 性能优化

1. **使用缓存**: 默认启用，减少重复API调用
2. **异步处理**: 并发获取多个数据源
3. **批量处理**: 对大量股票分析使用批处理
4. **资源管理**: 定期清理旧数据和缓存

## 🤝 贡献指南

欢迎贡献代码、报告问题或提出建议！

1. Fork项目
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送分支 (`git push origin feature/AmazingFeature`)
5. 开启Pull Request

## 📄 许可证

本项目采用MIT许可证 - 查看 [LICENSE](LICENSE) 文件了解详情

## ⚠️ 免责声明

**重要提醒**: 
- 本工具仅供学习和研究使用
- 不构成投资建议
- 投资有风险，入市需谨慎
- 使用本工具产生的任何投资决策后果由用户自行承担

## 🙏 致谢

- [RAG-Anything](https://github.com/HKUDS/RAG-Anything) - 香港大学黄超教授团队
- [LangChain](https://github.com/langchain-ai/langchain) - LLM应用框架
- [Streamlit](https://streamlit.io/) - Web应用框架
- [Backtrader](https://www.backtrader.com/) - 回测框架
- [Alpha Vantage](https://www.alphavantage.co/) - 市场数据API
- [News API](https://newsapi.org/) - 新闻数据API

## 📧 联系方式

如有问题或建议，请通过以下方式联系：

- 提交Issue: [GitHub Issues](https://github.com/yourusername/stock-analysis-assistant/issues)
- 邮件: your.email@example.com

---

<p align="center">Made with ❤️ by AI Stock Analysis Team</p>

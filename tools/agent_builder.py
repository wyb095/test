# tools/agent_builder.py
"""
LangChain Agent构建模块
提供智能股票分析助手的核心功能
"""

import os
import json
import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime
from pathlib import Path

# 修复导入问题 - 使用兼容的导入方式
try:
    # 尝试新版本导入
    from langchain_openai import ChatOpenAI
    from langchain.agents import AgentExecutor, create_structured_chat_agent
    from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
except ImportError:
    try:
        # 尝试旧版本导入
        from langchain.chat_models import ChatOpenAI
        from langchain.agents import initialize_agent, AgentType

        LEGACY_MODE = True
    except ImportError:
        raise ImportError("请安装langchain和langchain-openai: pip install langchain langchain-openai")
else:
    LEGACY_MODE = False

from langchain.memory import ConversationBufferWindowMemory
from langchain.schema import SystemMessage, HumanMessage, AIMessage
from langchain.tools import Tool, StructuredTool
from langchain.callbacks import StdOutCallbackHandler
from pydantic import BaseModel, Field

# 导入自定义模块
from data.alpha_vantage_client import AlphaVantageClient
from data.news_client import NewsAPIClient
from data.data_processor import DataProcessor
from analysis.technical_analysis import TechnicalAnalyzer
from analysis.fundamental_analysis import FundamentalAnalyzer
from config.settings import settings


class StockAnalysisAgent:
    """股票分析智能代理"""

    def __init__(self):
        """初始化代理"""
        self.llm = self._create_llm()
        self.memory = self._create_memory()
        self.tools = self._create_tools()
        self.agent = self._create_agent()
        self.data_processor = None
        self._setup_data_processor()

    def _create_llm(self):
        """创建语言模型"""
        return ChatOpenAI(
            model="gpt-4",
            temperature=0.7,
            openai_api_key=settings.OPENAI_API_KEY,
            max_tokens=2000
        )

    def _create_memory(self):
        """创建对话记忆"""
        return ConversationBufferWindowMemory(
            k=10,
            memory_key="chat_history",
            return_messages=True,
            output_key="output"
        )

    def _setup_data_processor(self):
        """设置数据处理器"""

        async def init_processor():
            av_client = AlphaVantageClient(settings.ALPHA_VANTAGE_API_KEY)
            news_client = NewsAPIClient(settings.NEWS_API_KEY)
            tech_analyzer = TechnicalAnalyzer()
            fund_analyzer = FundamentalAnalyzer()

            self.data_processor = DataProcessor(
                av_client, news_client, tech_analyzer, fund_analyzer
            )

        # 运行异步初始化
        asyncio.run(init_processor())

    def _create_tools(self):
        """创建工具集"""
        tools = []

        # 1. 获取股票价格
        class StockPriceInput(BaseModel):
            symbol: str = Field(description="股票代码")

        async def get_stock_price(symbol: str) -> str:
            """获取股票最新价格"""
            try:
                async with AlphaVantageClient(settings.ALPHA_VANTAGE_API_KEY) as client:
                    df = await client.get_daily_prices(symbol)
                    if not df.empty:
                        latest = df.iloc[-1]
                        return f"{symbol}的最新价格: ${latest['close']:.2f}, 成交量: {latest['volume']:,.0f}"
                    return f"无法获取{symbol}的价格数据"
            except Exception as e:
                return f"获取价格出错: {str(e)}"

        tools.append(StructuredTool(
            name="get_stock_price",
            func=lambda symbol: asyncio.run(get_stock_price(symbol)),
            description="获取股票的最新价格和成交量",
            args_schema=StockPriceInput
        ))

        # 2. 技术分析
        class TechnicalAnalysisInput(BaseModel):
            symbol: str = Field(description="股票代码")

        async def technical_analysis(symbol: str) -> str:
            """执行技术分析"""
            try:
                if self.data_processor:
                    result = await self.data_processor.get_technical_analysis(symbol)
                    if result["success"]:
                        analysis = result["data"]
                        return f"""
{symbol}技术分析结果:
- RSI: {analysis['indicators'].get('rsi', 'N/A'):.2f}
- MACD: {analysis['indicators'].get('macd', 'N/A'):.2f}
- 信号: {analysis['signals']['overall']}
- 原因: {', '.join(analysis['signals']['reasons'][:3])}
"""
                    return f"技术分析失败: {result['error']}"
                return "数据处理器未初始化"
            except Exception as e:
                return f"技术分析出错: {str(e)}"

        tools.append(StructuredTool(
            name="technical_analysis",
            func=lambda symbol: asyncio.run(technical_analysis(symbol)),
            description="对股票进行技术分析，包括RSI、MACD等指标",
            args_schema=TechnicalAnalysisInput
        ))

        # 3. 基本面分析
        class FundamentalAnalysisInput(BaseModel):
            symbol: str = Field(description="股票代码")

        async def fundamental_analysis(symbol: str) -> str:
            """执行基本面分析"""
            try:
                if self.data_processor:
                    result = await self.data_processor.get_fundamental_analysis(symbol)
                    if result["success"]:
                        analysis = result["data"]
                        return f"""
{symbol}基本面分析结果:
- 市盈率(P/E): {analysis['valuation_metrics'].get('pe_ratio', 'N/A')}
- 市净率(P/B): {analysis['valuation_metrics'].get('pb_ratio', 'N/A')}
- ROE: {analysis['profitability_metrics'].get('roe', 0) * 100:.1f}%
- 利润率: {analysis['profitability_metrics'].get('profit_margin', 0) * 100:.1f}%
"""
                    return f"基本面分析失败: {result['error']}"
                return "数据处理器未初始化"
            except Exception as e:
                return f"基本面分析出错: {str(e)}"

        tools.append(StructuredTool(
            name="fundamental_analysis",
            func=lambda symbol: asyncio.run(fundamental_analysis(symbol)),
            description="对股票进行基本面分析，包括市盈率、ROE等指标",
            args_schema=FundamentalAnalysisInput
        ))

        # 4. 新闻分析
        class NewsAnalysisInput(BaseModel):
            symbol: str = Field(description="股票代码")
            company_name: str = Field(description="公司名称", default="")

        async def news_analysis(symbol: str, company_name: str = "") -> str:
            """获取并分析新闻"""
            try:
                # 使用 NewsAPIClient 而不是 Yahoo Finance
                async with NewsAPIClient(settings.NEWS_API_KEY) as client:
                    # 使用公司名称或股票代码搜索新闻
                    query = company_name if company_name else symbol
                    news = await client.get_stock_news(symbol, query, days_back=7)

                    if news and news.get('articles'):
                        articles = news['articles'][:5]
                        sentiment = await client.analyze_sentiment(articles)

                        result = f"{symbol}最新新闻分析:\n"
                        result += f"整体情感: {sentiment['overall_sentiment']}\n"
                        result += f"情感分数: {sentiment['sentiment_score']:.2f}\n\n"
                        result += "最新新闻:\n"

                        for article in articles[:3]:
                            result += f"- {article['title']}\n"

                        return result
                    return f"未找到{symbol}的相关新闻"
            except Exception as e:
                return f"新闻分析出错: {str(e)}"

        tools.append(StructuredTool(
            name="news_analysis",
            func=lambda symbol, company_name="": asyncio.run(news_analysis(symbol, company_name)),
            description="获取并分析股票相关新闻的情感",
            args_schema=NewsAnalysisInput
        ))

        # 5. 历史数据查询
        class HistoricalDataInput(BaseModel):
            symbol: str = Field(description="股票代码")
            period: str = Field(description="时间周期", default="1mo")

        async def get_historical_data(symbol: str, period: str = "1mo") -> str:
            """获取历史数据"""
            try:
                async with AlphaVantageClient(settings.ALPHA_VANTAGE_API_KEY) as client:
                    df = await client.get_daily_prices(symbol, outputsize='full')

                    if not df.empty:
                        # 根据period截取数据
                        if period == "1mo":
                            df = df.tail(22)
                        elif period == "3mo":
                            df = df.tail(66)
                        elif period == "6mo":
                            df = df.tail(132)
                        elif period == "1y":
                            df = df.tail(252)

                        high = df['high'].max()
                        low = df['low'].min()
                        avg = df['close'].mean()

                        return f"""
{symbol}历史数据 ({period}):
- 最高价: ${high:.2f}
- 最低价: ${low:.2f}
- 平均价: ${avg:.2f}
- 数据点数: {len(df)}
"""
                    return f"无法获取{symbol}的历史数据"
            except Exception as e:
                return f"获取历史数据出错: {str(e)}"

        tools.append(StructuredTool(
            name="get_historical_data",
            func=lambda symbol, period="1mo": asyncio.run(get_historical_data(symbol, period)),
            description="获取股票的历史价格数据",
            args_schema=HistoricalDataInput
        ))

        return tools

    def _create_agent(self):
        """创建智能代理"""
        if LEGACY_MODE:
            # 使用旧版本的初始化方法
            return initialize_agent(
                tools=self.tools,
                llm=self.llm,
                agent=AgentType.STRUCTURED_CHAT_ZERO_SHOT_REACT_DESCRIPTION,
                memory=self.memory,
                verbose=True,
                max_iterations=5,
                early_stopping_method="generate",
                handle_parsing_errors=True
            )
        else:
            # 使用新版本的方法
            system_message = """你是一个专业的股票分析助手，可以帮助用户分析股票的技术面、基本面和市场情感。
你可以使用以下工具：
1. get_stock_price: 获取股票最新价格
2. technical_analysis: 进行技术分析
3. fundamental_analysis: 进行基本面分析
4. news_analysis: 分析相关新闻
5. get_historical_data: 获取历史数据

请根据用户的问题，选择合适的工具进行分析，并给出专业的建议。"""

            prompt = ChatPromptTemplate.from_messages([
                ("system", system_message),
                MessagesPlaceholder(variable_name="chat_history"),
                ("human", "{input}"),
                MessagesPlaceholder(variable_name="agent_scratchpad")
            ])

            agent = create_structured_chat_agent(
                llm=self.llm,
                tools=self.tools,
                prompt=prompt
            )

            return AgentExecutor(
                agent=agent,
                tools=self.tools,
                memory=self.memory,
                verbose=True,
                max_iterations=5,
                handle_parsing_errors=True,
                return_intermediate_steps=True
            )

    async def analyze(self, query: str) -> Dict:
        """
        分析用户查询

        Args:
            query: 用户查询

        Returns:
            分析结果
        """
        try:
            # 运行代理
            if LEGACY_MODE:
                response = self.agent.run(query)
            else:
                response = self.agent.invoke({"input": query})
                if isinstance(response, dict):
                    response = response.get("output", str(response))

            return {
                "success": True,
                "response": response
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }

    def reset_memory(self):
        """重置对话记忆"""
        self.memory.clear()

    def get_conversation_history(self) -> List[Dict]:
        """获取对话历史"""
        history = []
        for message in self.memory.chat_memory.messages:
            if isinstance(message, HumanMessage):
                history.append({"role": "user", "content": message.content})
            elif isinstance(message, AIMessage):
                history.append({"role": "assistant", "content": message.content})
        return history


class StockRecommendationSystem:
    """股票推荐系统"""

    def __init__(self):
        """初始化推荐系统"""
        self.tech_analyzer = TechnicalAnalyzer()
        self.fund_analyzer = FundamentalAnalyzer()

    async def analyze_stock(self, symbol: str) -> Dict:
        """
        分析单个股票

        Args:
            symbol: 股票代码

        Returns:
            分析结果
        """
        try:
            async with AlphaVantageClient(settings.ALPHA_VANTAGE_API_KEY) as av_client:
                # 获取数据
                prices = await av_client.get_daily_prices(symbol)
                overview = await av_client.get_company_overview(symbol)

                if prices.empty or not overview:
                    return {
                        "symbol": symbol,
                        "score": 0,
                        "recommendation": "NO_DATA"
                    }

                # 技术分析
                analyzed_df = self.tech_analyzer.analyze(prices)
                tech_signals = self.tech_analyzer.generate_signals(analyzed_df)

                # 基本面分析
                fund_analysis = self.fund_analyzer.analyze(overview)

                # 计算综合评分
                tech_score = self._calculate_tech_score(tech_signals)
                fund_score = self._calculate_fund_score(fund_analysis)
                total_score = (tech_score * 0.4 + fund_score * 0.6)

                # 生成推荐
                if total_score >= 70:
                    recommendation = "STRONG_BUY"
                elif total_score >= 55:
                    recommendation = "BUY"
                elif total_score >= 45:
                    recommendation = "HOLD"
                elif total_score >= 30:
                    recommendation = "SELL"
                else:
                    recommendation = "STRONG_SELL"

                return {
                    "symbol": symbol,
                    "score": total_score,
                    "tech_score": tech_score,
                    "fund_score": fund_score,
                    "recommendation": recommendation,
                    "tech_signal": tech_signals['overall'],
                    "reasons": tech_signals['reasons']
                }

        except Exception as e:
            return {
                "symbol": symbol,
                "score": 0,
                "recommendation": "ERROR",
                "error": str(e)
            }

    def _calculate_tech_score(self, signals: Dict) -> float:
        """计算技术分析评分"""
        score_map = {
            'STRONG_BUY': 100,
            'BUY': 75,
            'NEUTRAL': 50,
            'SELL': 25,
            'STRONG_SELL': 0
        }
        return score_map.get(signals['overall'], 50)

    def _calculate_fund_score(self, analysis: Dict) -> float:
        """计算基本面评分"""
        score = 50  # 基础分

        # PE比率评分
        pe = analysis['valuation_metrics'].get('pe_ratio', 0)
        if 0 < pe < 15:
            score += 10
        elif 15 <= pe < 25:
            score += 5
        elif pe > 40:
            score -= 10

        # ROE评分
        roe = analysis['profitability_metrics'].get('roe', 0)
        if roe > 0.20:
            score += 15
        elif roe > 0.15:
            score += 10
        elif roe > 0.10:
            score += 5
        elif roe < 0:
            score -= 15

        # 利润率评分
        margin = analysis['profitability_metrics'].get('profit_margin', 0)
        if margin > 0.20:
            score += 10
        elif margin > 0.10:
            score += 5
        elif margin < 0:
            score -= 10

        # 确保分数在0-100之间
        return max(0, min(100, score))

    async def get_recommendations(self, symbols: List[str],
                                  min_score: float = 60) -> List[Dict]:
        """
        获取股票推荐

        Args:
            symbols: 股票代码列表
            min_score: 最低评分阈值

        Returns:
            推荐列表
        """
        recommendations = []

        for symbol in symbols:
            result = await self.analyze_stock(symbol)
            if result['score'] >= min_score and result['recommendation'] != 'ERROR':
                recommendations.append(result)

        # 按评分排序
        recommendations.sort(key=lambda x: x['score'], reverse=True)

        return recommendations


# 简化的代理创建函数，用于Streamlit应用
def create_simple_agent():
    """创建简化版本的代理（用于Streamlit）"""
    try:
        agent = StockAnalysisAgent()
        return agent
    except Exception as e:
        print(f"创建代理失败: {str(e)}")
        return None


# 测试函数
async def test_agent():
    """测试代理功能"""
    agent = StockAnalysisAgent()

    # 测试查询
    queries = [
        "AAPL的最新价格是多少？",
        "分析AAPL的技术面",
        "AAPL的基本面如何？",
        "AAPL最近有什么新闻？"
    ]

    for query in queries:
        print(f"\n查询: {query}")
        result = await agent.analyze(query)
        if result['success']:
            print(f"回答: {result['response']}")
        else:
            print(f"错误: {result['error']}")


if __name__ == "__main__":
    # 运行测试
    asyncio.run(test_agent())
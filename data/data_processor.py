# data/data_processor.py
"""
数据处理和集成模块
整合多个数据源，提供统一的数据接口
"""

import asyncio
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import json
from pathlib import Path


class DataProcessor:
    """数据处理器基类 - 导出用"""
    pass


class StockDataProcessor(DataProcessor):
    """股票数据处理器"""

    def __init__(self, alpha_vantage_client, news_client, technical_analyzer, fundamental_analyzer):
        """
        初始化数据处理器

        Args:
            alpha_vantage_client: Alpha Vantage客户端
            news_client: News API客户端
            technical_analyzer: 技术分析器
            fundamental_analyzer: 基本面分析器
        """
        self.av_client = alpha_vantage_client
        self.news_client = news_client
        self.tech_analyzer = technical_analyzer
        self.fund_analyzer = fundamental_analyzer
        self.cache = {}

    async def get_comprehensive_analysis(self, symbol: str,
                                         include_news: bool = True,
                                         days_back: int = 7) -> Dict:
        """
        获取全面的股票分析

        Args:
            symbol: 股票代码
            include_news: 是否包含新闻分析
            days_back: 获取多少天的新闻

        Returns:
            综合分析结果
        """
        result = {
            'symbol': symbol,
            'timestamp': datetime.now().isoformat(),
            'market_data': {},
            'technical_analysis': {},
            'fundamental_analysis': {},
            'news_analysis': {},
            'overall_recommendation': {}
        }

        try:
            # 并发获取所有数据
            tasks = [
                self._get_market_data(symbol),
                self._get_technical_analysis(symbol),
                self._get_fundamental_analysis(symbol)
            ]

            if include_news:
                tasks.append(self._get_news_analysis(symbol, days_back))

            results = await asyncio.gather(*tasks, return_exceptions=True)

            # 处理市场数据
            if not isinstance(results[0], Exception):
                result['market_data'] = results[0]
            else:
                print(f"获取市场数据出错: {results[0]}")

            # 处理技术分析
            if not isinstance(results[1], Exception):
                result['technical_analysis'] = results[1]
            else:
                print(f"技术分析出错: {results[1]}")

            # 处理基本面分析
            if not isinstance(results[2], Exception):
                result['fundamental_analysis'] = results[2]
            else:
                print(f"基本面分析出错: {results[2]}")

            # 处理新闻分析
            if include_news and len(results) > 3 and not isinstance(results[3], Exception):
                result['news_analysis'] = results[3]
            elif include_news and len(results) > 3:
                print(f"获取新闻时出错: {results[3]}")

            # 生成综合建议
            result['overall_recommendation'] = self._generate_recommendation(result)

        except Exception as e:
            result['error'] = str(e)
            print(f"综合分析出错: {e}")

        return result

    async def _get_market_data(self, symbol: str) -> Dict:
        """获取市场数据"""
        market_data = {}

        try:
            # 使用Alpha Vantage API获取数据
            daily_prices = await self.av_client.get_daily_prices(symbol)
            if not daily_prices.empty:
                latest = daily_prices.iloc[-1]
                previous = daily_prices.iloc[-2] if len(daily_prices) > 1 else latest

                market_data['current_price'] = float(latest['close'])
                market_data['previous_close'] = float(previous['close'])
                market_data['change'] = float(latest['close'] - previous['close'])
                market_data['change_percent'] = (market_data['change'] / float(previous['close'])) * 100
                market_data['volume'] = int(latest['volume'])
                market_data['high'] = float(latest['high'])
                market_data['low'] = float(latest['low'])

                # 计算统计数据
                market_data['52_week_high'] = float(daily_prices['high'].max())
                market_data['52_week_low'] = float(daily_prices['low'].min())
                market_data['50_day_avg'] = float(daily_prices['close'].tail(50).mean()) if len(
                    daily_prices) >= 50 else float(daily_prices['close'].mean())
                market_data['200_day_avg'] = float(daily_prices['close'].tail(200).mean()) if len(
                    daily_prices) >= 200 else float(daily_prices['close'].mean())
                market_data['volatility'] = float(daily_prices['close'].pct_change().std() * np.sqrt(252))
        except Exception as e:
            print(f"获取市场数据失败: {e}")
            market_data['error'] = str(e)

        return market_data

    async def _get_technical_analysis(self, symbol: str) -> Dict:
        """获取技术分析"""
        tech_analysis = {}

        try:
            # 获取价格数据
            daily_prices = await self.av_client.get_daily_prices(symbol)

            if not daily_prices.empty:
                # 调用同步技术分析方法
                analyzed_df = await asyncio.get_event_loop().run_in_executor(
                    None, self.tech_analyzer.analyze, daily_prices
                )

                # 获取最新指标值
                latest = analyzed_df.iloc[-1]

                # 技术指标
                tech_analysis['indicators'] = {
                    'rsi': float(latest['rsi']) if 'rsi' in latest and not pd.isna(latest['rsi']) else None,
                    'macd': float(latest['macd']) if 'macd' in latest and not pd.isna(latest['macd']) else None,
                    'macd_signal': float(latest['macd_signal']) if 'macd_signal' in latest and not pd.isna(
                        latest['macd_signal']) else None,
                    'bb_upper': float(latest['bb_upper']) if 'bb_upper' in latest and not pd.isna(
                        latest['bb_upper']) else None,
                    'bb_middle': float(latest['bb_middle']) if 'bb_middle' in latest and not pd.isna(
                        latest['bb_middle']) else None,
                    'bb_lower': float(latest['bb_lower']) if 'bb_lower' in latest and not pd.isna(
                        latest['bb_lower']) else None,
                    'sma_20': float(latest['sma_20']) if 'sma_20' in latest and not pd.isna(latest['sma_20']) else None,
                    'sma_50': float(latest['sma_50']) if 'sma_50' in latest and not pd.isna(latest['sma_50']) else None,
                    'sma_200': float(latest['sma_200']) if 'sma_200' in latest and not pd.isna(
                        latest['sma_200']) else None,
                    'atr': float(latest['atr']) if 'atr' in latest and not pd.isna(latest['atr']) else None,
                    'adx': float(latest['adx']) if 'adx' in latest and not pd.isna(latest['adx']) else None
                }

                # 生成信号
                tech_analysis['signals'] = await asyncio.get_event_loop().run_in_executor(
                    None, self.tech_analyzer.generate_signals, analyzed_df
                )

                # 识别形态
                tech_analysis['patterns'] = await asyncio.get_event_loop().run_in_executor(
                    None, self.tech_analyzer.identify_patterns, daily_prices
                )
        except Exception as e:
            print(f"技术分析失败: {e}")
            tech_analysis['error'] = str(e)

        return tech_analysis

    async def _get_fundamental_analysis(self, symbol: str) -> Dict:
        """获取基本面分析"""
        fund_analysis = {}

        try:
            # 获取公司概况
            overview = await self.av_client.get_company_overview(symbol)

            if overview and isinstance(overview, dict):
                # 分析公司数据
                analysis = await asyncio.get_event_loop().run_in_executor(
                    None, self.fund_analyzer.analyze, overview
                )
                fund_analysis.update(analysis)

                # 获取财务报表数据
                try:
                    earnings = await self.av_client.get_earnings(symbol)
                    if earnings:
                        fund_analysis['earnings'] = earnings
                except Exception as e:
                    print(f"获取财务数据失败: {e}")

                # 财务健康评估
                profit_margin = 0
                roe = 0

                if 'profitability_metrics' in analysis:
                    profit_margin = analysis['profitability_metrics'].get('profit_margin', 0)
                    roe = analysis['profitability_metrics'].get('roe', 0)

                financial_data = {
                    'profit_margin': profit_margin,
                    'roe': roe,
                    'debt_to_equity': 0.5,  # 默认值
                    'current_ratio': 2.0  # 默认值
                }

                sector = 'Technology'  # 默认行业
                if 'company_info' in analysis:
                    sector = analysis['company_info'].get('sector', 'Technology')

                fund_analysis['financial_health'] = await asyncio.get_event_loop().run_in_executor(
                    None, self.fund_analyzer.evaluate_financial_health, financial_data, sector
                )
            else:
                fund_analysis['error'] = "无法获取公司概况数据"
        except Exception as e:
            print(f"基本面分析失败: {e}")
            fund_analysis['error'] = str(e)

        return fund_analysis

    async def _get_news_analysis(self, symbol: str, days_back: int) -> Dict:
        """获取新闻分析"""
        news_analysis = {}

        try:
            # 获取公司名称
            overview = await self.av_client.get_company_overview(symbol)
            company_name = ''
            if overview and isinstance(overview, dict):
                company_name = overview.get('Name', '')

            # 获取新闻
            articles = await self.news_client.get_stock_news(symbol, company_name, days_back)

            if articles:
                # 情感分析
                sentiment = await asyncio.get_event_loop().run_in_executor(
                    None, self.news_client.analyze_sentiment, articles
                )
                news_analysis['sentiment'] = sentiment

                # 提取关键新闻
                news_analysis['key_articles'] = [
                    {
                        'title': article.get('title', ''),
                        'description': article.get('description', ''),
                        'source': article.get('source', {}).get('name', ''),
                        'publishedAt': article.get('publishedAt', ''),
                        'url': article.get('url', '')
                    }
                    for article in articles[:5]  # 只保留前5条新闻
                ]
            else:
                news_analysis['error'] = "未找到相关新闻"
        except Exception as e:
            print(f"新闻分析失败: {e}")
            news_analysis['error'] = str(e)

        return news_analysis

    def _generate_recommendation(self, analysis_data: Dict) -> Dict:
        """
        生成投资建议

        Args:
            analysis_data: 综合分析数据

        Returns:
            投资建议
        """
        recommendation = {
            'action': 'HOLD',  # BUY, SELL, HOLD
            'confidence': 50,  # 0-100
            'reasons': [],
            'risks': [],
            'opportunities': []
        }

        score = 0  # -10 到 +10
        factors = 0

        # 技术分析评分
        if 'technical_analysis' in analysis_data and 'indicators' in analysis_data['technical_analysis']:
            indicators = analysis_data['technical_analysis']['indicators']

            # RSI评分
            if indicators.get('rsi'):
                rsi = indicators['rsi']
                if rsi < 30:
                    score += 2
                    recommendation['opportunities'].append("RSI显示超卖")
                elif rsi > 70:
                    score -= 2
                    recommendation['risks'].append("RSI显示超买")
                else:
                    score += 0.5
                factors += 1

            # MACD评分
            if indicators.get('macd') and indicators.get('macd_signal'):
                if indicators['macd'] > indicators['macd_signal']:
                    score += 1
                    recommendation['reasons'].append("MACD金叉信号")
                else:
                    score -= 1
                    recommendation['risks'].append("MACD死叉信号")
                factors += 1

            # 移动平均线评分
            if 'market_data' in analysis_data and analysis_data['market_data'].get('current_price'):
                current_price = analysis_data['market_data']['current_price']

                if indicators.get('sma_50') and indicators.get('sma_200'):
                    if indicators['sma_50'] > indicators['sma_200']:
                        score += 1
                        recommendation['reasons'].append("50日均线在200日均线上方")

                    if current_price > indicators['sma_50']:
                        score += 0.5
                        recommendation['reasons'].append("价格在50日均线上方")
                    factors += 1

        # 基本面分析评分
        if 'fundamental_analysis' in analysis_data:
            fund_data = analysis_data['fundamental_analysis']

            # 估值评分
            if 'valuation_metrics' in fund_data:
                pe_ratio = fund_data['valuation_metrics'].get('pe_ratio', 0)
                if 0 < pe_ratio < 15:
                    score += 1
                    recommendation['opportunities'].append("估值较低")
                elif pe_ratio > 30:
                    score -= 1
                    recommendation['risks'].append("估值较高")
                factors += 1

            # 财务健康评分
            if 'financial_health' in fund_data:
                health_score = fund_data['financial_health'].get('overall_score', 50)
                if health_score >= 75:
                    score += 2
                    recommendation['reasons'].append("财务状况优秀")
                elif health_score < 25:
                    score -= 2
                    recommendation['risks'].append("财务状况较差")
                factors += 2

        # 新闻情感评分
        if 'news_analysis' in analysis_data and 'sentiment' in analysis_data['news_analysis']:
            sentiment = analysis_data['news_analysis']['sentiment']
            sentiment_score = sentiment.get('sentiment_score', 0)

            if sentiment_score > 0.2:
                score += 1
                recommendation['reasons'].append("市场情绪积极")
            elif sentiment_score < -0.2:
                score -= 1
                recommendation['risks'].append("市场情绪消极")
            factors += 1

        # 计算最终建议
        if factors > 0:
            final_score = score / factors
            recommendation['confidence'] = min(abs(final_score) * 50, 100)

            if final_score > 0.3:
                recommendation['action'] = 'BUY'
            elif final_score < -0.3:
                recommendation['action'] = 'SELL'
            else:
                recommendation['action'] = 'HOLD'

        return recommendation

    def generate_report(self, analysis_data: Dict) -> str:
        """
        生成分析报告

        Args:
            analysis_data: 分析数据

        Returns:
            Markdown格式的报告
        """
        symbol = analysis_data['symbol']
        timestamp = analysis_data['timestamp']

        report = f"""# {symbol} 股票分析报告

生成时间: {timestamp}

## 1. 市场数据概览

"""

        # 市场数据
        if 'market_data' in analysis_data:
            market = analysis_data['market_data']
            if 'current_price' in market:
                report += f"""
- **当前价格**: ${market.get('current_price', 'N/A'):.2f}
- **日涨跌**: {market.get('change', 0):.2f} ({market.get('change_percent', 0):.2f}%)
- **成交量**: {market.get('volume', 0):,}
- **52周最高**: ${market.get('52_week_high', 0):.2f}
- **52周最低**: ${market.get('52_week_low', 0):.2f}
- **波动率**: {market.get('volatility', 0):.2%}

"""
            elif 'error' in market:
                report += f"⚠️ 获取市场数据失败: {market['error']}\n\n"

        # 技术分析
        report += "## 2. 技术分析\n\n"
        if 'technical_analysis' in analysis_data:
            tech = analysis_data['technical_analysis']

            if 'indicators' in tech:
                indicators = tech['indicators']
                report += "### 关键指标\n\n"
                if indicators.get('rsi') is not None:
                    report += f"- **RSI**: {indicators['rsi']:.2f}\n"
                if indicators.get('macd') is not None:
                    report += f"- **MACD**: {indicators['macd']:.4f}\n"
                if indicators.get('adx') is not None:
                    report += f"- **ADX**: {indicators['adx']:.2f}\n"

            if 'signals' in tech:
                report += "\n### 交易信号\n\n"
                for indicator, signal in tech['signals'].items():
                    report += f"- **{indicator}**: {signal}\n"

            if 'patterns' in tech and tech['patterns']:
                report += "\n### 识别的形态\n\n"
                for pattern in tech['patterns']:
                    report += f"- {pattern}\n"

            if 'error' in tech:
                report += f"⚠️ 技术分析失败: {tech['error']}\n\n"

        # 基本面分析
        report += "\n## 3. 基本面分析\n\n"
        if 'fundamental_analysis' in analysis_data:
            fund = analysis_data['fundamental_analysis']

            if 'company_info' in fund:
                info = fund['company_info']
                report += "### 公司信息\n\n"
                report += f"- **公司名称**: {info.get('name', 'N/A')}\n"
                report += f"- **行业**: {info.get('sector', 'N/A')}\n"
                report += f"- **市值**: {info.get('market_cap', 'N/A')}\n"

            if 'valuation_metrics' in fund:
                val = fund['valuation_metrics']
                report += "\n### 估值指标\n\n"
                if val.get('pe_ratio'):
                    report += f"- **市盈率(P/E)**: {val['pe_ratio']:.2f}\n"
                if val.get('pb_ratio'):
                    report += f"- **市净率(P/B)**: {val['pb_ratio']:.2f}\n"
                report += f"- **股息率**: {val.get('dividend_yield', 0):.2%}\n"

            if 'financial_health' in fund:
                health = fund['financial_health']
                report += f"\n### 财务健康度\n\n"
                report += f"- **评分**: {health.get('overall_score', 0):.0f}/100\n"
                report += f"- **评估**: {health.get('overall_assessment', 'N/A')}\n"

            if 'error' in fund:
                report += f"⚠️ 基本面分析失败: {fund['error']}\n\n"

        # 新闻分析
        if 'news_analysis' in analysis_data and analysis_data['news_analysis']:
            report += "\n## 4. 市场情绪\n\n"
            news = analysis_data['news_analysis']

            if 'sentiment' in news:
                sentiment = news['sentiment']
                report += f"- **整体情感**: {sentiment.get('overall_sentiment', 'N/A')}\n"
                report += f"- **情感分数**: {sentiment.get('sentiment_score', 0):.2f}\n"
                report += f"- **新闻统计**: 正面({sentiment.get('positive_articles', 0)}) / "
                report += f"中性({sentiment.get('neutral_articles', 0)}) / "
                report += f"负面({sentiment.get('negative_articles', 0)})\n"

            if 'error' in news:
                report += f"⚠️ 新闻分析失败: {news['error']}\n\n"

        # 投资建议
        report += "\n## 5. 投资建议\n\n"
        if 'overall_recommendation' in analysis_data:
            rec = analysis_data['overall_recommendation']
            report += f"### **建议操作: {rec.get('action', 'HOLD')}**\n"
            report += f"**置信度**: {rec.get('confidence', 0):.0f}%\n\n"

            if rec.get('reasons'):
                report += "**支持理由**:\n"
                for reason in rec['reasons']:
                    report += f"- {reason}\n"

            if rec.get('opportunities'):
                report += "\n**机会**:\n"
                for opp in rec['opportunities']:
                    report += f"- {opp}\n"

            if rec.get('risks'):
                report += "\n**风险**:\n"
                for risk in rec['risks']:
                    report += f"- {risk}\n"

        report += "\n---\n*本报告仅供参考，不构成投资建议。投资有风险，入市需谨慎。*"

        return report


# 导出类
__all__ = ['DataProcessor', 'StockDataProcessor']


# 使用示例
async def test_data_processor():
    """测试数据处理器"""
    from config.settings import settings
    from data.alpha_vantage_client import AlphaVantageClient
    from data.news_client import NewsAPIClient
    from analysis.technical_analysis import TechnicalAnalyzer
    from analysis.fundamental_analysis import FundamentalAnalyzer

    # 初始化各个组件
    async with AlphaVantageClient(settings.ALPHA_VANTAGE_API_KEY) as av_client:
        async with NewsAPIClient(settings.NEWS_API_KEY) as news_client:
            tech_analyzer = TechnicalAnalyzer()
            fund_analyzer = FundamentalAnalyzer()

            # 创建数据处理器
            processor = StockDataProcessor(
                av_client, news_client, tech_analyzer, fund_analyzer
            )

            # 获取综合分析
            symbol = "AAPL"
            print(f"正在分析 {symbol}...")
            analysis = await processor.get_comprehensive_analysis(symbol)

            # 生成报告
            report = processor.generate_report(analysis)

            # 保存报告
            report_path = f"{symbol}_analysis_report.md"
            with open(report_path, 'w', encoding='utf-8') as f:
                f.write(report)

            print(f"\n分析报告已保存到: {report_path}")
            print("\n=== 投资建议 ===")
            rec = analysis.get('overall_recommendation', {})
            print(f"建议: {rec.get('action', 'N/A')}")
            print(f"置信度: {rec.get('confidence', 0):.0f}%")


if __name__ == "__main__":
    asyncio.run(test_data_processor())
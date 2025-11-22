# analysis/fundamental_analysis.py
"""
基本面分析模块
提供财务比率计算、估值分析和财务健康度评估
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta


class FundamentalAnalyzer:
    """基本面分析器"""

    def __init__(self):
        """初始化基本面分析器"""
        self.metrics = {}
        self.industry_benchmarks = self._load_industry_benchmarks()

    def _load_industry_benchmarks(self) -> Dict:
        """
        加载行业基准数据

        Returns:
            行业基准字典
        """
        return {
            'technology': {
                'pe_ratio': 25,
                'pb_ratio': 4.5,
                'roe': 0.20,
                'debt_to_equity': 0.5,
                'current_ratio': 2.0,
                'profit_margin': 0.20
            },
            'financial': {
                'pe_ratio': 15,
                'pb_ratio': 1.5,
                'roe': 0.12,
                'debt_to_equity': 2.0,
                'current_ratio': 1.2,
                'profit_margin': 0.15
            },
            'healthcare': {
                'pe_ratio': 20,
                'pb_ratio': 3.0,
                'roe': 0.15,
                'debt_to_equity': 0.6,
                'current_ratio': 1.8,
                'profit_margin': 0.15
            },
            'consumer': {
                'pe_ratio': 18,
                'pb_ratio': 2.5,
                'roe': 0.15,
                'debt_to_equity': 0.8,
                'current_ratio': 1.5,
                'profit_margin': 0.10
            },
            'energy': {
                'pe_ratio': 12,
                'pb_ratio': 1.2,
                'roe': 0.08,
                'debt_to_equity': 1.0,
                'current_ratio': 1.3,
                'profit_margin': 0.08
            }
        }

    # ==================== 盈利能力指标 ====================

    def calculate_eps(self, net_income: float, shares_outstanding: float) -> float:
        """
        计算每股收益（EPS）

        Args:
            net_income: 净利润
            shares_outstanding: 流通股数

        Returns:
            每股收益
        """
        if shares_outstanding == 0:
            return 0
        return net_income / shares_outstanding

    def calculate_pe_ratio(self, price: float, eps: float) -> float:
        """
        计算市盈率（P/E Ratio）

        Args:
            price: 股价
            eps: 每股收益

        Returns:
            市盈率
        """
        if eps <= 0:
            return float('inf')
        return price / eps

    def calculate_peg_ratio(self, pe_ratio: float, growth_rate: float) -> float:
        """
        计算PEG比率

        Args:
            pe_ratio: 市盈率
            growth_rate: 增长率（百分比）

        Returns:
            PEG比率
        """
        if growth_rate <= 0:
            return float('inf')
        return pe_ratio / growth_rate

    def calculate_profit_margin(self, net_income: float, revenue: float) -> float:
        """
        计算净利润率

        Args:
            net_income: 净利润
            revenue: 营业收入

        Returns:
            净利润率
        """
        if revenue == 0:
            return 0
        return net_income / revenue

    def calculate_gross_margin(self, gross_profit: float, revenue: float) -> float:
        """
        计算毛利率

        Args:
            gross_profit: 毛利润
            revenue: 营业收入

        Returns:
            毛利率
        """
        if revenue == 0:
            return 0
        return gross_profit / revenue

    def calculate_operating_margin(self, operating_income: float, revenue: float) -> float:
        """
        计算营业利润率

        Args:
            operating_income: 营业利润
            revenue: 营业收入

        Returns:
            营业利润率
        """
        if revenue == 0:
            return 0
        return operating_income / revenue

    # ==================== 资产效率指标 ====================

    def calculate_roe(self, net_income: float, shareholders_equity: float) -> float:
        """
        计算净资产收益率（ROE）

        Args:
            net_income: 净利润
            shareholders_equity: 股东权益

        Returns:
            净资产收益率
        """
        if shareholders_equity == 0:
            return 0
        return net_income / shareholders_equity

    def calculate_roa(self, net_income: float, total_assets: float) -> float:
        """
        计算总资产收益率（ROA）

        Args:
            net_income: 净利润
            total_assets: 总资产

        Returns:
            总资产收益率
        """
        if total_assets == 0:
            return 0
        return net_income / total_assets

    def calculate_roic(self, ebit: float, tax_rate: float,
                       invested_capital: float) -> float:
        """
        计算投入资本回报率（ROIC）

        Args:
            ebit: 息税前利润
            tax_rate: 税率
            invested_capital: 投入资本

        Returns:
            投入资本回报率
        """
        if invested_capital == 0:
            return 0
        nopat = ebit * (1 - tax_rate)
        return nopat / invested_capital

    def calculate_asset_turnover(self, revenue: float, avg_total_assets: float) -> float:
        """
        计算资产周转率

        Args:
            revenue: 营业收入
            avg_total_assets: 平均总资产

        Returns:
            资产周转率
        """
        if avg_total_assets == 0:
            return 0
        return revenue / avg_total_assets

    # ==================== 估值指标 ====================

    def calculate_pb_ratio(self, price: float, book_value_per_share: float) -> float:
        """
        计算市净率（P/B Ratio）

        Args:
            price: 股价
            book_value_per_share: 每股净资产

        Returns:
            市净率
        """
        if book_value_per_share <= 0:
            return float('inf')
        return price / book_value_per_share

    def calculate_ps_ratio(self, market_cap: float, revenue: float) -> float:
        """
        计算市销率（P/S Ratio）

        Args:
            market_cap: 市值
            revenue: 营业收入

        Returns:
            市销率
        """
        if revenue == 0:
            return float('inf')
        return market_cap / revenue

    def calculate_ev_ebitda(self, enterprise_value: float, ebitda: float) -> float:
        """
        计算企业价值倍数（EV/EBITDA）

        Args:
            enterprise_value: 企业价值
            ebitda: 息税折旧摊销前利润

        Returns:
            EV/EBITDA
        """
        if ebitda <= 0:
            return float('inf')
        return enterprise_value / ebitda

    def calculate_dividend_yield(self, dividend_per_share: float, price: float) -> float:
        """
        计算股息收益率

        Args:
            dividend_per_share: 每股股息
            price: 股价

        Returns:
            股息收益率
        """
        if price == 0:
            return 0
        return dividend_per_share / price

    # ==================== 财务健康指标 ====================

    def calculate_current_ratio(self, current_assets: float,
                                current_liabilities: float) -> float:
        """
        计算流动比率

        Args:
            current_assets: 流动资产
            current_liabilities: 流动负债

        Returns:
            流动比率
        """
        if current_liabilities == 0:
            return float('inf')
        return current_assets / current_liabilities

    def calculate_quick_ratio(self, current_assets: float, inventory: float,
                              current_liabilities: float) -> float:
        """
        计算速动比率

        Args:
            current_assets: 流动资产
            inventory: 存货
            current_liabilities: 流动负债

        Returns:
            速动比率
        """
        if current_liabilities == 0:
            return float('inf')
        return (current_assets - inventory) / current_liabilities

    def calculate_debt_to_equity(self, total_debt: float,
                                 shareholders_equity: float) -> float:
        """
        计算债务股本比

        Args:
            total_debt: 总债务
            shareholders_equity: 股东权益

        Returns:
            债务股本比
        """
        if shareholders_equity == 0:
            return float('inf')
        return total_debt / shareholders_equity

    def calculate_interest_coverage(self, ebit: float, interest_expense: float) -> float:
        """
        计算利息覆盖率

        Args:
            ebit: 息税前利润
            interest_expense: 利息费用

        Returns:
            利息覆盖率
        """
        if interest_expense == 0:
            return float('inf')
        return ebit / interest_expense

    # ==================== 综合分析 ====================

    def analyze(self, overview_data: Dict) -> Dict:
        """
        分析公司概况数据（analyze_company_overview 的别名）

        Args:
            overview_data: 公司概况数据（来自Alpha Vantage）

        Returns:
            分析结果
        """
        return self.analyze_company_overview(overview_data)

    def analyze_company_overview(self, overview_data: Dict) -> Dict:
        """
        分析公司概况数据

        Args:
            overview_data: 公司概况数据（来自Alpha Vantage）

        Returns:
            分析结果字典
        """
        analysis = {
            'company_info': {},
            'valuation_metrics': {},
            'profitability_metrics': {},
            'financial_health': {},
            'growth_metrics': {}
        }

        # 公司信息
        analysis['company_info'] = {
            'name': overview_data.get('Name', 'N/A'),
            'sector': overview_data.get('Sector', 'N/A'),
            'industry': overview_data.get('Industry', 'N/A'),
            'market_cap': overview_data.get('MarketCapitalization', 'N/A'),
            'employees': overview_data.get('FullTimeEmployees', 'N/A')
        }

        # 估值指标
        pe_ratio = float(overview_data.get('PERatio', 0) or 0)
        peg_ratio = float(overview_data.get('PEGRatio', 0) or 0)
        pb_ratio = float(overview_data.get('PriceToBookRatio', 0) or 0)
        ps_ratio = float(overview_data.get('PriceToSalesRatioTTM', 0) or 0)

        analysis['valuation_metrics'] = {
            'pe_ratio': pe_ratio,
            'peg_ratio': peg_ratio,
            'pb_ratio': pb_ratio,
            'ps_ratio': ps_ratio,
            'dividend_yield': float(overview_data.get('DividendYield', 0) or 0)
        }

        # 盈利能力指标
        analysis['profitability_metrics'] = {
            'profit_margin': float(overview_data.get('ProfitMargin', 0) or 0),
            'operating_margin': float(overview_data.get('OperatingMarginTTM', 0) or 0),
            'roe': float(overview_data.get('ReturnOnEquityTTM', 0) or 0),
            'roa': float(overview_data.get('ReturnOnAssetsTTM', 0) or 0),
            'eps': float(overview_data.get('EPS', 0) or 0)
        }

        # 成长性指标
        analysis['growth_metrics'] = {
            'revenue_growth': float(overview_data.get('QuarterlyRevenueGrowthYOY', 0) or 0),
            'earnings_growth': float(overview_data.get('QuarterlyEarningsGrowthYOY', 0) or 0)
        }

        return analysis

    def calculate_intrinsic_value(self, free_cash_flow: float,
                                  growth_rate: float,
                                  discount_rate: float,
                                  terminal_growth_rate: float,
                                  shares_outstanding: float,
                                  years: int = 5) -> float:
        """
        使用DCF模型计算内在价值

        Args:
            free_cash_flow: 自由现金流
            growth_rate: 增长率
            discount_rate: 折现率
            terminal_growth_rate: 终值增长率
            shares_outstanding: 流通股数
            years: 预测年数

        Returns:
            每股内在价值
        """
        if shares_outstanding == 0:
            return 0

        # 计算未来现金流现值
        pv_future_cash_flows = 0
        for year in range(1, years + 1):
            future_cf = free_cash_flow * ((1 + growth_rate) ** year)
            pv = future_cf / ((1 + discount_rate) ** year)
            pv_future_cash_flows += pv

        # 计算终值
        terminal_cf = free_cash_flow * ((1 + growth_rate) ** years) * (1 + terminal_growth_rate)
        terminal_value = terminal_cf / (discount_rate - terminal_growth_rate)
        pv_terminal_value = terminal_value / ((1 + discount_rate) ** years)

        # 总价值
        total_value = pv_future_cash_flows + pv_terminal_value

        # 每股价值
        intrinsic_value_per_share = total_value / shares_outstanding

        return intrinsic_value_per_share

    def evaluate_financial_health(self, financial_data: Dict,
                                  sector: str = 'technology') -> Dict:
        """
        评估财务健康度

        Args:
            financial_data: 财务数据
            sector: 行业分类

        Returns:
            评估结果
        """
        evaluation = {
            'overall_score': 0,
            'strengths': [],
            'weaknesses': [],
            'recommendations': []
        }

        benchmarks = self.industry_benchmarks.get(sector.lower(),
                                                  self.industry_benchmarks['technology'])

        score = 0
        total_metrics = 0

        # 评估盈利能力
        if 'profit_margin' in financial_data:
            profit_margin = financial_data['profit_margin']
            benchmark_margin = benchmarks['profit_margin']

            if profit_margin > benchmark_margin * 1.2:
                evaluation['strengths'].append(f"优秀的利润率 ({profit_margin:.1%})")
                score += 2
            elif profit_margin > benchmark_margin * 0.8:
                score += 1
            else:
                evaluation['weaknesses'].append(f"利润率偏低 ({profit_margin:.1%})")
            total_metrics += 2

        # 评估ROE
        if 'roe' in financial_data:
            roe = financial_data['roe']
            benchmark_roe = benchmarks['roe']

            if roe > benchmark_roe * 1.2:
                evaluation['strengths'].append(f"高净资产收益率 ({roe:.1%})")
                score += 2
            elif roe > benchmark_roe * 0.8:
                score += 1
            else:
                evaluation['weaknesses'].append(f"净资产收益率偏低 ({roe:.1%})")
            total_metrics += 2

        # 评估债务水平
        if 'debt_to_equity' in financial_data:
            de_ratio = financial_data['debt_to_equity']
            benchmark_de = benchmarks['debt_to_equity']

            if de_ratio < benchmark_de * 0.8:
                evaluation['strengths'].append(f"低债务水平 ({de_ratio:.2f})")
                score += 2
            elif de_ratio < benchmark_de * 1.2:
                score += 1
            else:
                evaluation['weaknesses'].append(f"债务水平偏高 ({de_ratio:.2f})")
                evaluation['recommendations'].append("考虑降低债务水平以改善财务灵活性")
            total_metrics += 2

        # 评估流动性
        if 'current_ratio' in financial_data:
            current_ratio = financial_data['current_ratio']
            benchmark_cr = benchmarks['current_ratio']

            if current_ratio > benchmark_cr:
                evaluation['strengths'].append(f"良好的流动性 ({current_ratio:.2f})")
                score += 1
            else:
                evaluation['weaknesses'].append(f"流动性不足 ({current_ratio:.2f})")
                evaluation['recommendations'].append("增强流动性管理以应对短期债务")
            total_metrics += 1

        # 计算总分
        if total_metrics > 0:
            evaluation['overall_score'] = (score / total_metrics) * 100

        # 生成建议
        if evaluation['overall_score'] >= 75:
            evaluation['overall_assessment'] = "财务健康状况优秀"
        elif evaluation['overall_score'] >= 50:
            evaluation['overall_assessment'] = "财务健康状况良好"
        elif evaluation['overall_score'] >= 25:
            evaluation['overall_assessment'] = "财务健康状况一般，需要改善"
        else:
            evaluation['overall_assessment'] = "财务健康状况较差，需要重点关注"

        return evaluation

    def compare_with_peers(self, company_data: Dict,
                           peer_data: List[Dict]) -> Dict:
        """
        与同行对比分析

        Args:
            company_data: 公司数据
            peer_data: 同行数据列表

        Returns:
            对比分析结果
        """
        comparison = {
            'ranking': {},
            'relative_strength': [],
            'relative_weakness': []
        }

        metrics = ['pe_ratio', 'pb_ratio', 'roe', 'profit_margin', 'debt_to_equity']

        for metric in metrics:
            if metric not in company_data:
                continue

            company_value = company_data[metric]
            peer_values = [p.get(metric, 0) for p in peer_data if metric in p]

            if not peer_values:
                continue

            # 计算排名
            all_values = peer_values + [company_value]

            # 对于债务比率，越低越好
            if metric == 'debt_to_equity':
                all_values.sort()
            else:
                all_values.sort(reverse=True)

            rank = all_values.index(company_value) + 1
            total = len(all_values)
            percentile = (total - rank + 1) / total * 100

            comparison['ranking'][metric] = {
                'rank': rank,
                'total': total,
                'percentile': percentile
            }

            # 判断相对优劣
            if percentile >= 75:
                comparison['relative_strength'].append(f"{metric}: 行业前25%")
            elif percentile <= 25:
                comparison['relative_weakness'].append(f"{metric}: 行业后25%")

        return comparison


# 使用示例
async def test_fundamental_analysis():
    """测试基本面分析模块"""
    import asyncio
    from data.alpha_vantage_client import AlphaVantageClient
    from config.settings import settings

    analyzer = FundamentalAnalyzer()

    async with AlphaVantageClient(settings.ALPHA_VANTAGE_API_KEY) as client:
        symbol = "AAPL"

        # 获取公司概况
        overview = await client.get_company_overview(symbol)

        if overview:
            # 分析公司数据
            analysis = analyzer.analyze_company_overview(overview)

            print(f"\n{symbol} 基本面分析结果：")
            print("=" * 60)

            # 公司信息
            print(f"\n公司信息：")
            for key, value in analysis['company_info'].items():
                print(f"  {key}: {value}")

            # 估值指标
            print(f"\n估值指标：")
            for key, value in analysis['valuation_metrics'].items():
                if isinstance(value, float):
                    print(f"  {key}: {value:.2f}")
                else:
                    print(f"  {key}: {value}")

            # 盈利能力
            print(f"\n盈利能力指标：")
            for key, value in analysis['profitability_metrics'].items():
                if 'margin' in key or key in ['roe', 'roa']:
                    print(f"  {key}: {value:.1%}")
                else:
                    print(f"  {key}: {value:.2f}")

            # 财务健康评估
            financial_data = {
                'profit_margin': analysis['profitability_metrics']['profit_margin'],
                'roe': analysis['profitability_metrics']['roe'],
                'debt_to_equity': 0.5,  # 示例值
                'current_ratio': 2.0  # 示例值
            }

            health_evaluation = analyzer.evaluate_financial_health(
                financial_data,
                analysis['company_info']['sector']
            )

            print(f"\n财务健康评估：")
            print(f"  总体评分: {health_evaluation['overall_score']:.0f}/100")
            print(f"  评估结果: {health_evaluation['overall_assessment']}")

            if health_evaluation['strengths']:
                print(f"  优势:")
                for strength in health_evaluation['strengths']:
                    print(f"    - {strength}")

            if health_evaluation['weaknesses']:
                print(f"  劣势:")
                for weakness in health_evaluation['weaknesses']:
                    print(f"    - {weakness}")

            if health_evaluation['recommendations']:
                print(f"  建议:")
                for rec in health_evaluation['recommendations']:
                    print(f"    - {rec}")


if __name__ == "__main__":
    asyncio.run(test_fundamental_analysis())

# backtest/backtester.py
"""
回测系统模块
使用Backtrader框架进行策略回测和性能分析
"""

import backtrader as bt
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
import yfinance as yf
import asyncio
import json
from pathlib import Path

# 导入自定义模块
import sys
sys.path.append('..')

class BaseStrategy(bt.Strategy):
    """基础策略类"""
    
    params = (
        ('printlog', True),
        ('stop_loss', 0.05),  # 止损比例
        ('take_profit', 0.15),  # 止盈比例
        ('position_size', 0.95),  # 仓位比例
    )
    
    def __init__(self):
        # 记录订单
        self.order = None
        self.buyprice = None
        self.buycomm = None
        self.trades = []
        
    def log(self, txt, dt=None):
        """日志函数"""
        if self.params.printlog:
            dt = dt or self.datas[0].datetime.date(0)
            print(f'{dt.isoformat()} {txt}')
    
    def notify_order(self, order):
        """订单通知"""
        if order.status in [order.Submitted, order.Accepted]:
            return
        
        if order.status in [order.Completed]:
            if order.isbuy():
                self.log(
                    f'买入执行, 价格: {order.executed.price:.2f}, '
                    f'成本: {order.executed.value:.2f}, '
                    f'手续费: {order.executed.comm:.2f}'
                )
                self.buyprice = order.executed.price
                self.buycomm = order.executed.comm
            else:
                self.log(
                    f'卖出执行, 价格: {order.executed.price:.2f}, '
                    f'成本: {order.executed.value:.2f}, '
                    f'手续费: {order.executed.comm:.2f}'
                )
            
            self.bar_executed = len(self)
        
        elif order.status in [order.Canceled, order.Margin, order.Rejected]:
            self.log('订单取消/保证金不足/拒绝')
        
        self.order = None
    
    def notify_trade(self, trade):
        """交易通知"""
        if not trade.isclosed:
            return
        
        self.log(f'交易利润, 毛利润: {trade.pnl:.2f}, 净利润: {trade.pnlcomm:.2f}')
        
        # 记录交易
        self.trades.append({
            'date': self.datas[0].datetime.date(0).isoformat(),
            'pnl': trade.pnl,
            'pnlcomm': trade.pnlcomm,
            'commission': trade.commission
        })

class TechnicalStrategy(BaseStrategy):
    """技术分析策略"""
    
    params = (
        ('sma_period', 20),
        ('rsi_period', 14),
        ('rsi_upper', 70),
        ('rsi_lower', 30),
        ('macd_fast', 12),
        ('macd_slow', 26),
        ('macd_signal', 9),
    )
    
    def __init__(self):
        super().__init__()
        
        # 技术指标
        self.sma = bt.indicators.SMA(
            self.datas[0].close,
            period=self.params.sma_period
        )
        
        self.rsi = bt.indicators.RSI(
            self.datas[0].close,
            period=self.params.rsi_period
        )
        
        self.macd = bt.indicators.MACD(
            self.datas[0].close,
            period_me1=self.params.macd_fast,
            period_me2=self.params.macd_slow,
            period_signal=self.params.macd_signal
        )
        
        self.bb = bt.indicators.BollingerBands(
            self.datas[0].close,
            period=20,
            devfactor=2
        )
        
        # 交易信号
        self.buy_signal = bt.And(
            self.datas[0].close > self.sma,
            self.rsi < self.params.rsi_upper,
            self.macd.macd > self.macd.signal
        )
        
        self.sell_signal = bt.Or(
            self.datas[0].close < self.sma,
            self.rsi > self.params.rsi_upper
        )
    
    def next(self):
        """策略逻辑"""
        # 检查是否有未完成订单
        if self.order:
            return
        
        # 如果没有持仓
        if not self.position:
            # 买入信号
            if self.buy_signal[0]:
                # 计算仓位大小
                size = int(self.broker.cash * self.params.position_size / self.datas[0].close[0])
                self.order = self.buy(size=size)
                self.log(f'买入信号: RSI={self.rsi[0]:.2f}, MACD信号交叉')
        
        else:
            # 卖出信号
            if self.sell_signal[0]:
                self.order = self.sell()
                self.log(f'卖出信号: RSI={self.rsi[0]:.2f} 或 价格跌破SMA')
            
            # 止损/止盈
            elif self.buyprice:
                current_price = self.datas[0].close[0]
                
                # 止损
                if current_price <= self.buyprice * (1 - self.params.stop_loss):
                    self.order = self.sell()
                    self.log(f'止损触发: 当前价格={current_price:.2f}, 买入价={self.buyprice:.2f}')
                
                # 止盈
                elif current_price >= self.buyprice * (1 + self.params.take_profit):
                    self.order = self.sell()
                    self.log(f'止盈触发: 当前价格={current_price:.2f}, 买入价={self.buyprice:.2f}')

class AIEnhancedStrategy(BaseStrategy):
    """AI增强策略"""
    
    params = (
        ('ai_threshold', 0.6),  # AI信号阈值
        ('use_sentiment', True),  # 是否使用情感分析
        ('use_fundamental', True),  # 是否使用基本面
    )
    
    def __init__(self):
        super().__init__()
        
        # 技术指标
        self.sma20 = bt.indicators.SMA(self.datas[0].close, period=20)
        self.sma50 = bt.indicators.SMA(self.datas[0].close, period=50)
        self.rsi = bt.indicators.RSI(self.datas[0].close, period=14)
        
        # AI信号（这里使用简化的逻辑，实际应该调用AI模型）
        self.ai_signal_score = 0
        
    async def get_ai_signal(self, symbol: str) -> float:
        """获取AI信号（异步）"""
        try:
            from data.data_processor import DataProcessor
            processor = DataProcessor()
            
            # 获取综合分析
            report = await processor.generate_comprehensive_report(symbol)
            
            # 转换为信号分数（0-1）
            score = report.get('overall_score', 50) / 100
            
            # 考虑情感分析
            if self.params.use_sentiment and 'sentiment' in report:
                sentiment_score = (report['sentiment'].get('sentiment_score', 0) + 1) / 2
                score = score * 0.7 + sentiment_score * 0.3
            
            return score
        except:
            return 0.5  # 默认中性
    
    def prenext(self):
        """数据不足时的处理"""
        pass
    
    def next(self):
        """策略逻辑"""
        if self.order:
            return
        
        # 简化的AI信号（实际应该异步获取）
        # 这里使用技术指标组合模拟AI信号
        technical_score = 0
        
        # SMA交叉
        if self.sma20[0] > self.sma50[0]:
            technical_score += 0.3
        
        # RSI信号
        if 30 < self.rsi[0] < 70:
            technical_score += 0.3
        elif self.rsi[0] <= 30:
            technical_score += 0.5
        
        # 价格动量
        if len(self.datas[0].close) > 5:
            momentum = (self.datas[0].close[0] - self.datas[0].close[-5]) / self.datas[0].close[-5]
            if momentum > 0:
                technical_score += 0.2
        
        # 综合AI分数
        ai_score = min(technical_score, 1.0)
        
        # 交易决策
        if not self.position:
            if ai_score >= self.params.ai_threshold:
                size = int(self.broker.cash * self.params.position_size / self.datas[0].close[0])
                self.order = self.buy(size=size)
                self.log(f'AI买入信号: 分数={ai_score:.2f}')
        else:
            if ai_score < (1 - self.params.ai_threshold):
                self.order = self.sell()
                self.log(f'AI卖出信号: 分数={ai_score:.2f}')

class MeanReversionStrategy(BaseStrategy):
    """均值回归策略"""
    
    params = (
        ('period', 20),
        ('devfactor', 2.0),
        ('size', 100),
    )
    
    def __init__(self):
        super().__init__()
        
        # 布林带
        self.bb = bt.indicators.BollingerBands(
            self.datas[0].close,
            period=self.params.period,
            devfactor=self.params.devfactor
        )
        
        # Z-Score
        self.zscore = (self.datas[0].close - self.bb.mid) / (self.bb.top - self.bb.mid)
    
    def next(self):
        """策略逻辑"""
        if self.order:
            return
        
        # 价格低于下轨买入（超卖）
        if not self.position:
            if self.datas[0].close[0] < self.bb.bot[0]:
                self.order = self.buy(size=self.params.size)
                self.log(f'均值回归买入: 价格={self.datas[0].close[0]:.2f}, 下轨={self.bb.bot[0]:.2f}')
        
        # 价格高于上轨卖出（超买）
        else:
            if self.datas[0].close[0] > self.bb.top[0]:
                self.order = self.sell(size=self.params.size)
                self.log(f'均值回归卖出: 价格={self.datas[0].close[0]:.2f}, 上轨={self.bb.top[0]:.2f}')
            
            # 回到中轨附近也可以卖出
            elif abs(self.zscore[0]) < 0.1:
                self.order = self.sell(size=self.params.size)
                self.log(f'回归中轨卖出: Z-Score={self.zscore[0]:.2f}')

class Backtester:
    """回测引擎"""
    
    def __init__(self):
        """初始化回测器"""
        self.cerebro = None
        self.results = None
        self.strategy = None
    
    def prepare_data(self, symbol: str, start_date: str, end_date: str) -> pd.DataFrame:
        """
        准备回测数据
        
        Args:
            symbol: 股票代码
            start_date: 开始日期
            end_date: 结束日期
        
        Returns:
            股票价格DataFrame
        """
        # 获取数据
        stock = yf.Ticker(symbol)
        data = stock.history(start=start_date, end=end_date)
        
        # 确保数据格式正确
        data.index = pd.to_datetime(data.index)
        data = data[['Open', 'High', 'Low', 'Close', 'Volume']]
        
        return data
    
    def setup_cerebro(self, initial_cash: float = 100000, commission: float = 0.001):
        """
        设置回测引擎
        
        Args:
            initial_cash: 初始资金
            commission: 手续费率
        """
        self.cerebro = bt.Cerebro()
        
        # 设置初始资金
        self.cerebro.broker.setcash(initial_cash)
        
        # 设置手续费
        self.cerebro.broker.setcommission(commission=commission)
        
        # 添加分析器
        self.cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name='sharpe')
        self.cerebro.addanalyzer(bt.analyzers.DrawDown, _name='drawdown')
        self.cerebro.addanalyzer(bt.analyzers.Returns, _name='returns')
        self.cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name='trades')
        self.cerebro.addanalyzer(bt.analyzers.SQN, _name='sqn')
    
    def run_backtest(self, 
                     symbol: str,
                     strategy_class: bt.Strategy,
                     start_date: str,
                     end_date: str,
                     initial_cash: float = 100000,
                     **strategy_params) -> Dict:
        """
        运行回测
        
        Args:
            symbol: 股票代码
            strategy_class: 策略类
            start_date: 开始日期
            end_date: 结束日期
            initial_cash: 初始资金
            **strategy_params: 策略参数
        
        Returns:
            回测结果
        """
        # 准备数据
        data = self.prepare_data(symbol, start_date, end_date)
        
        if data.empty:
            raise ValueError(f"无法获取{symbol}的数据")
        
        # 设置回测引擎
        self.setup_cerebro(initial_cash)
        
        # 添加数据
        data_feed = bt.feeds.PandasData(dataname=data)
        self.cerebro.adddata(data_feed)
        
        # 添加策略
        self.cerebro.addstrategy(strategy_class, **strategy_params)
        
        # 记录初始值
        initial_value = self.cerebro.broker.getvalue()
        
        # 运行回测
        self.results = self.cerebro.run()
        self.strategy = self.results[0]
        
        # 获取最终值
        final_value = self.cerebro.broker.getvalue()
        
        # 分析结果
        analysis = self._analyze_results(initial_value, final_value)
        
        return analysis
    
    def _analyze_results(self, initial_value: float, final_value: float) -> Dict:
        """分析回测结果"""
        
        # 基本指标
        total_return = (final_value - initial_value) / initial_value
        
        # 获取分析器结果
        sharpe = self.strategy.analyzers.sharpe.get_analysis()
        drawdown = self.strategy.analyzers.drawdown.get_analysis()
        returns = self.strategy.analyzers.returns.get_analysis()
        trades = self.strategy.analyzers.trades.get_analysis()
        sqn = self.strategy.analyzers.sqn.get_analysis()
        
        # 交易统计
        trade_stats = {
            'total': trades.total.total if 'total' in trades else 0,
            'won': trades.won.total if 'won' in trades else 0,
            'lost': trades.lost.total if 'lost' in trades else 0,
            'win_rate': trades.won.total / trades.total.total if trades.total.total > 0 else 0
        }
        
        # 构建结果
        results = {
            'initial_value': initial_value,
            'final_value': final_value,
            'total_return': total_return * 100,  # 转换为百分比
            'annual_return': returns.get('rnorm100', 0),
            'sharpe_ratio': sharpe.get('sharperatio', 0),
            'max_drawdown': drawdown.get('max', {}).get('drawdown', 0),
            'sqn': sqn.get('sqn', 0),
            'trades': trade_stats,
            'trade_history': self.strategy.trades if hasattr(self.strategy, 'trades') else []
        }
        
        return results
    
    def plot_results(self):
        """绘制回测结果"""
        if self.cerebro:
            self.cerebro.plot(style='candlestick')
    
    def compare_strategies(self,
                         symbol: str,
                         strategies: List[Tuple[bt.Strategy, Dict]],
                         start_date: str,
                         end_date: str,
                         initial_cash: float = 100000) -> pd.DataFrame:
        """
        比较多个策略
        
        Args:
            symbol: 股票代码
            strategies: 策略列表 [(策略类, 参数字典)]
            start_date: 开始日期
            end_date: 结束日期
            initial_cash: 初始资金
        
        Returns:
            比较结果DataFrame
        """
        results = []
        
        for strategy_class, params in strategies:
            try:
                # 运行回测
                result = self.run_backtest(
                    symbol=symbol,
                    strategy_class=strategy_class,
                    start_date=start_date,
                    end_date=end_date,
                    initial_cash=initial_cash,
                    **params
                )
                
                # 添加策略名称
                result['strategy'] = strategy_class.__name__
                results.append(result)
                
            except Exception as e:
                print(f"策略{strategy_class.__name__}回测失败: {str(e)}")
                continue
        
        # 创建比较DataFrame
        df = pd.DataFrame(results)
        
        # 排序
        df = df.sort_values('total_return', ascending=False)
        
        return df
    
    def optimize_strategy(self,
                        symbol: str,
                        strategy_class: bt.Strategy,
                        param_ranges: Dict,
                        start_date: str,
                        end_date: str,
                        initial_cash: float = 100000) -> Dict:
        """
        策略参数优化
        
        Args:
            symbol: 股票代码
            strategy_class: 策略类
            param_ranges: 参数范围 {'param1': [val1, val2], 'param2': [val3, val4]}
            start_date: 开始日期
            end_date: 结束日期
            initial_cash: 初始资金
        
        Returns:
            优化结果
        """
        # 准备数据
        data = self.prepare_data(symbol, start_date, end_date)
        
        # 设置回测引擎
        cerebro = bt.Cerebro(optStrategy=True)
        cerebro.broker.setcash(initial_cash)
        cerebro.broker.setcommission(commission=0.001)
        
        # 添加数据
        data_feed = bt.feeds.PandasData(dataname=data)
        cerebro.adddata(data_feed)
        
        # 添加策略和参数范围
        strat_kwargs = {}
        for param, values in param_ranges.items():
            strat_kwargs[param] = values
        
        cerebro.optstrategy(strategy_class, **strat_kwargs)
        
        # 添加分析器
        cerebro.addanalyzer(bt.analyzers.Returns, _name='returns')
        cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name='sharpe')
        
        # 运行优化
        results = cerebro.run(maxcpus=1)
        
        # 分析优化结果
        best_result = None
        best_return = -float('inf')
        
        for result in results:
            strat = result[0]
            returns = strat.analyzers.returns.get_analysis()
            total_return = returns.get('rtot', 0)
            
            if total_return > best_return:
                best_return = total_return
                best_result = {
                    'params': strat.params._getkwargs(),
                    'return': total_return * 100,
                    'sharpe': strat.analyzers.sharpe.get_analysis().get('sharperatio', 0)
                }
        
        return best_result

# 使用示例
def test_backtester():
    """测试回测系统"""
    
    # 创建回测器
    backtester = Backtester()
    
    # 回测参数
    symbol = "AAPL"
    start_date = "2023-01-01"
    end_date = "2024-01-01"
    
    # 运行单个策略回测
    print("运行技术策略回测...")
    result = backtester.run_backtest(
        symbol=symbol,
        strategy_class=TechnicalStrategy,
        start_date=start_date,
        end_date=end_date,
        initial_cash=100000,
        sma_period=20,
        rsi_period=14
    )
    
    print(f"\n回测结果:")
    print(f"总收益率: {result['total_return']:.2f}%")
    print(f"年化收益率: {result['annual_return']:.2f}%")
    print(f"夏普比率: {result['sharpe_ratio']:.2f}")
    print(f"最大回撤: {result['max_drawdown']:.2f}%")
    print(f"交易次数: {result['trades']['total']}")
    print(f"胜率: {result['trades']['win_rate']:.2%}")
    
    # 比较多个策略
    print("\n比较多个策略...")
    strategies = [
        (TechnicalStrategy, {'sma_period': 20, 'rsi_period': 14}),
        (MeanReversionStrategy, {'period': 20, 'devfactor': 2.0}),
        (AIEnhancedStrategy, {'ai_threshold': 0.6})
    ]
    
    comparison = backtester.compare_strategies(
        symbol=symbol,
        strategies=strategies,
        start_date=start_date,
        end_date=end_date
    )
    
    print("\n策略比较:")
    print(comparison[['strategy', 'total_return', 'sharpe_ratio', 'max_drawdown']])
    
    # 参数优化
    print("\n优化策略参数...")
    param_ranges = {
        'sma_period': range(10, 50, 10),
        'rsi_period': range(10, 20, 2)
    }
    
    best_params = backtester.optimize_strategy(
        symbol=symbol,
        strategy_class=TechnicalStrategy,
        param_ranges=param_ranges,
        start_date=start_date,
        end_date=end_date
    )
    
    print(f"\n最佳参数:")
    print(f"参数: {best_params['params']}")
    print(f"收益率: {best_params['return']:.2f}%")
    print(f"夏普比率: {best_params['sharpe']:.2f}")

if __name__ == "__main__":
    test_backtester()

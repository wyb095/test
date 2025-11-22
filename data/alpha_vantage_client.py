# data/alpha_vantage_client.py
"""
Alpha Vantage API客户端
用于获取股票市场数据
"""

import asyncio
import aiohttp
import pandas as pd
from typing import Dict, Optional, List, Any
from datetime import datetime, timedelta
import json
from pathlib import Path
import os


class AlphaVantageClient:
    """Alpha Vantage API客户端"""

    def __init__(self, api_key: str):
        """
        初始化Alpha Vantage客户端

        Args:
            api_key: Alpha Vantage API密钥
        """
        self.api_key = api_key
        self.base_url = "https://www.alphavantage.co/query"
        self.session = None
        self.cache_dir = Path("data_storage/market_data")
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.rate_limit_delay = 12  # Alpha Vantage免费版限制5次/分钟
        self.last_request_time = None

    async def __aenter__(self):
        """异步上下文管理器入口"""
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器退出"""
        if self.session:
            await self.session.close()

    async def _rate_limit(self):
        """速率限制"""
        if self.last_request_time:
            elapsed = (datetime.now() - self.last_request_time).total_seconds()
            if elapsed < self.rate_limit_delay:
                await asyncio.sleep(self.rate_limit_delay - elapsed)
        self.last_request_time = datetime.now()

    async def _make_request(self, params: Dict) -> Dict:
        """
        发送API请求

        Args:
            params: 请求参数

        Returns:
            响应数据
        """
        # 添加API密钥
        params['apikey'] = self.api_key

        # 速率限制
        await self._rate_limit()

        try:
            if not self.session:
                self.session = aiohttp.ClientSession()

            async with self.session.get(self.base_url, params=params) as response:
                if response.status == 200:
                    data = await response.json()

                    # 检查API错误
                    if "Error Message" in data:
                        raise ValueError(f"API错误: {data['Error Message']}")
                    if "Note" in data:
                        print(f"API提示: {data['Note']}")
                        # API限流，返回缓存数据或空数据
                        return {}

                    return data
                else:
                    raise aiohttp.ClientError(f"请求失败: {response.status}")
        except Exception as e:
            print(f"API请求错误: {e}")
            return {}

    async def get_daily_prices(self, symbol: str, outputsize: str = 'compact') -> pd.DataFrame:
        """
        获取日线价格数据

        Args:
            symbol: 股票代码
            outputsize: 'compact'(100天)或'full'(全部数据)

        Returns:
            价格数据DataFrame
        """
        # 检查缓存
        cache_file = self.cache_dir / f"{symbol}_daily_{outputsize}.json"
        if cache_file.exists():
            # 检查缓存是否过期（1小时）
            if (datetime.now() - datetime.fromtimestamp(cache_file.stat().st_mtime)).seconds < 3600:
                with open(cache_file, 'r') as f:
                    data = json.load(f)
                    if 'Time Series (Daily)' in data:
                        df = pd.DataFrame.from_dict(data['Time Series (Daily)'], orient='index')
                        df.index = pd.to_datetime(df.index)
                        df = df.sort_index()
                        # 重命名列
                        df.columns = ['open', 'high', 'low', 'close', 'volume']
                        # 转换数据类型
                        for col in ['open', 'high', 'low', 'close']:
                            df[col] = pd.to_numeric(df[col])
                        df['volume'] = pd.to_numeric(df['volume'], errors='coerce').fillna(0).astype(int)
                        return df

        # 发送API请求
        params = {
            'function': 'TIME_SERIES_DAILY',
            'symbol': symbol,
            'outputsize': outputsize
        }

        data = await self._make_request(params)

        # 保存缓存
        if data and 'Time Series (Daily)' in data:
            with open(cache_file, 'w') as f:
                json.dump(data, f)

            # 转换为DataFrame
            df = pd.DataFrame.from_dict(data['Time Series (Daily)'], orient='index')
            df.index = pd.to_datetime(df.index)
            df = df.sort_index()

            # 重命名列
            df.columns = ['open', 'high', 'low', 'close', 'volume']

            # 转换数据类型
            for col in ['open', 'high', 'low', 'close']:
                df[col] = pd.to_numeric(df[col])
            df['volume'] = pd.to_numeric(df['volume'], errors='coerce').fillna(0).astype(int)

            return df

        return pd.DataFrame()

    async def get_company_overview(self, symbol: str) -> Dict:
        """
        获取公司概况

        Args:
            symbol: 股票代码

        Returns:
            公司概况数据
        """
        # 检查缓存
        cache_file = self.cache_dir / f"{symbol}_overview.json"
        if cache_file.exists():
            # 缓存有效期24小时
            if (datetime.now() - datetime.fromtimestamp(cache_file.stat().st_mtime)).seconds < 86400:
                with open(cache_file, 'r') as f:
                    return json.load(f)

        # 发送API请求
        params = {
            'function': 'OVERVIEW',
            'symbol': symbol
        }

        data = await self._make_request(params)

        # 保存缓存
        if data and 'Symbol' in data:
            with open(cache_file, 'w') as f:
                json.dump(data, f)

        return data

    async def get_earnings(self, symbol: str) -> List[Dict]:
        """
        获取财报数据

        Args:
            symbol: 股票代码

        Returns:
            财报数据列表
        """
        params = {
            'function': 'EARNINGS',
            'symbol': symbol
        }

        data = await self._make_request(params)

        if 'quarterlyEarnings' in data:
            return data['quarterlyEarnings']

        return []

    async def get_rsi(self, symbol: str, interval: str = 'daily',
                      time_period: int = 14, series_type: str = 'close') -> pd.DataFrame:
        """
        获取RSI指标

        Args:
            symbol: 股票代码
            interval: 时间间隔
            time_period: RSI周期
            series_type: 价格类型

        Returns:
            RSI数据
        """
        # 检查缓存
        cache_file = self.cache_dir / f"{symbol}_RSI_{time_period}_{interval}.json"
        if cache_file.exists():
            if (datetime.now() - datetime.fromtimestamp(cache_file.stat().st_mtime)).seconds < 3600:
                with open(cache_file, 'r') as f:
                    data = json.load(f)
                    if 'Technical Analysis: RSI' in data:
                        df = pd.DataFrame.from_dict(data['Technical Analysis: RSI'], orient='index')
                        df.index = pd.to_datetime(df.index)
                        df = df.sort_index()
                        df.columns = ['rsi']
                        df['rsi'] = pd.to_numeric(df['rsi'])
                        return df

        params = {
            'function': 'RSI',
            'symbol': symbol,
            'interval': interval,
            'time_period': time_period,
            'series_type': series_type
        }

        data = await self._make_request(params)

        if 'Technical Analysis: RSI' in data:
            # 保存缓存
            with open(cache_file, 'w') as f:
                json.dump(data, f)

            # 转换为DataFrame
            df = pd.DataFrame.from_dict(data['Technical Analysis: RSI'], orient='index')
            df.index = pd.to_datetime(df.index)
            df = df.sort_index()
            df.columns = ['rsi']
            df['rsi'] = pd.to_numeric(df['rsi'])

            return df

        return pd.DataFrame()

    async def get_macd(self, symbol: str, interval: str = 'daily',
                       fast_period: int = 12, slow_period: int = 26,
                       signal_period: int = 9, series_type: str = 'close') -> pd.DataFrame:
        """
        获取MACD指标

        Args:
            symbol: 股票代码
            interval: 时间间隔
            fast_period: 快线周期
            slow_period: 慢线周期
            signal_period: 信号线周期
            series_type: 价格类型

        Returns:
            MACD数据
        """
        params = {
            'function': 'MACD',
            'symbol': symbol,
            'interval': interval,
            'fastperiod': fast_period,
            'slowperiod': slow_period,
            'signalperiod': signal_period,
            'series_type': series_type
        }

        data = await self._make_request(params)

        if 'Technical Analysis: MACD' in data:
            # 转换为DataFrame
            df = pd.DataFrame.from_dict(data['Technical Analysis: MACD'], orient='index')
            df.index = pd.to_datetime(df.index)
            df = df.sort_index()

            # 转换数据类型
            for col in df.columns:
                df[col] = pd.to_numeric(df[col])

            return df

        return pd.DataFrame()

    async def get_sma(self, symbol: str, interval: str = 'daily',
                      time_period: int = 20, series_type: str = 'close') -> pd.DataFrame:
        """
        获取SMA指标

        Args:
            symbol: 股票代码
            interval: 时间间隔
            time_period: SMA周期
            series_type: 价格类型

        Returns:
            SMA数据
        """
        params = {
            'function': 'SMA',
            'symbol': symbol,
            'interval': interval,
            'time_period': time_period,
            'series_type': series_type
        }

        data = await self._make_request(params)

        if 'Technical Analysis: SMA' in data:
            # 转换为DataFrame
            df = pd.DataFrame.from_dict(data['Technical Analysis: SMA'], orient='index')
            df.index = pd.to_datetime(df.index)
            df = df.sort_index()
            df.columns = [f'sma_{time_period}']
            df[f'sma_{time_period}'] = pd.to_numeric(df[f'sma_{time_period}'])

            return df

        return pd.DataFrame()

    async def search_symbol(self, keywords: str) -> List[Dict]:
        """
        搜索股票代码

        Args:
            keywords: 搜索关键词

        Returns:
            搜索结果列表
        """
        params = {
            'function': 'SYMBOL_SEARCH',
            'keywords': keywords
        }

        data = await self._make_request(params)

        if 'bestMatches' in data:
            return data['bestMatches']

        return []


# 测试函数
async def test_alpha_vantage():
    """测试Alpha Vantage客户端"""
    from config.settings import settings

    async with AlphaVantageClient(settings.ALPHA_VANTAGE_API_KEY) as client:
        # 测试获取日线数据
        print("测试获取AAPL日线数据...")
        daily_prices = await client.get_daily_prices("AAPL")
        if not daily_prices.empty:
            print(f"获取到{len(daily_prices)}条数据")
            print(f"最新价格: ${daily_prices.iloc[-1]['close']:.2f}")
        else:
            print("未获取到日线数据")

        # 测试获取公司概况
        print("\n测试获取AAPL公司概况...")
        overview = await client.get_company_overview("AAPL")
        if overview:
            print(f"公司名称: {overview.get('Name', 'N/A')}")
            print(f"行业: {overview.get('Sector', 'N/A')}")
            print(f"市值: {overview.get('MarketCapitalization', 'N/A')}")
        else:
            print("未获取到公司概况")

        # 测试获取RSI
        print("\n测试获取AAPL RSI指标...")
        rsi_data = await client.get_rsi("AAPL")
        if not rsi_data.empty:
            print(f"最新RSI: {rsi_data.iloc[-1]['rsi']:.2f}")
        else:
            print("未获取到RSI数据")


if __name__ == "__main__":
    asyncio.run(test_alpha_vantage())
# analysis/technical_analysis.py
"""
技术分析模块
提供各种技术指标计算和分析功能
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, timedelta
import warnings

warnings.filterwarnings('ignore')


class TechnicalAnalyzer:
    """技术分析器"""

    def __init__(self):
        """初始化技术分析器"""
        self.indicators = {}

    # ==================== 移动平均线 ====================

    def calculate_sma(self, data: pd.Series, period: int) -> pd.Series:
        """
        简单移动平均线（SMA）

        Args:
            data: 价格序列
            period: 周期

        Returns:
            SMA序列
        """
        return data.rolling(window=period).mean()

    def calculate_ema(self, data: pd.Series, period: int) -> pd.Series:
        """
        指数移动平均线（EMA）

        Args:
            data: 价格序列
            period: 周期

        Returns:
            EMA序列
        """
        return data.ewm(span=period, adjust=False).mean()

    def calculate_wma(self, data: pd.Series, period: int) -> pd.Series:
        """
        加权移动平均线（WMA）

        Args:
            data: 价格序列
            period: 周期

        Returns:
            WMA序列
        """
        weights = np.arange(1, period + 1)
        wma = data.rolling(window=period).apply(
            lambda x: np.dot(x, weights) / weights.sum(), raw=True
        )
        return wma

    def calculate_ma_system(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        计算移动平均线系统

        Args:
            df: 包含价格数据的DataFrame

        Returns:
            添加了MA指标的DataFrame
        """
        # 短期均线
        df['MA5'] = self.calculate_sma(df['close'], 5)
        df['MA10'] = self.calculate_sma(df['close'], 10)

        # 中期均线
        df['MA20'] = self.calculate_sma(df['close'], 20)
        df['MA30'] = self.calculate_sma(df['close'], 30)
        df['MA50'] = self.calculate_sma(df['close'], 50)

        # 长期均线
        if len(df) >= 60:
            df['MA60'] = self.calculate_sma(df['close'], 60)
        if len(df) >= 120:
            df['MA120'] = self.calculate_sma(df['close'], 120)
        if len(df) >= 200:
            df['MA200'] = self.calculate_sma(df['close'], 200)
        if len(df) >= 250:
            df['MA250'] = self.calculate_sma(df['close'], 250)

        # EMA
        df['EMA12'] = self.calculate_ema(df['close'], 12)
        df['EMA26'] = self.calculate_ema(df['close'], 26)

        return df

    # ==================== 趋势指标 ====================

    def calculate_macd(self, data: pd.Series,
                       fast_period: int = 12,
                       slow_period: int = 26,
                       signal_period: int = 9) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """
        MACD指标

        Args:
            data: 价格序列
            fast_period: 快速EMA周期
            slow_period: 慢速EMA周期
            signal_period: 信号线周期

        Returns:
            MACD线, 信号线, 柱状图
        """
        ema_fast = self.calculate_ema(data, fast_period)
        ema_slow = self.calculate_ema(data, slow_period)

        macd_line = ema_fast - ema_slow
        signal_line = self.calculate_ema(macd_line, signal_period)
        histogram = macd_line - signal_line

        return macd_line, signal_line, histogram

    def calculate_rsi(self, data: pd.Series, period: int = 14) -> pd.Series:
        """
        RSI指标

        Args:
            data: 价格序列
            period: 周期

        Returns:
            RSI序列
        """
        delta = data.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()

        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))

        return rsi

    def calculate_stochastic(self, df: pd.DataFrame, period: int = 14,
                             smooth_k: int = 3, smooth_d: int = 3) -> Tuple[pd.Series, pd.Series]:
        """
        随机指标

        Args:
            df: 包含OHLC数据的DataFrame
            period: 周期
            smooth_k: K线平滑周期
            smooth_d: D线平滑周期

        Returns:
            K线, D线
        """
        low_min = df['low'].rolling(window=period).min()
        high_max = df['high'].rolling(window=period).max()

        k_percent = ((df['close'] - low_min) / (high_max - low_min)) * 100
        k = k_percent.rolling(window=smooth_k).mean()
        d = k.rolling(window=smooth_d).mean()

        return k, d

    def calculate_bollinger_bands(self, data: pd.Series, period: int = 20,
                                  num_std: float = 2) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """
        布林带

        Args:
            data: 价格序列
            period: 周期
            num_std: 标准差倍数

        Returns:
            上轨, 中轨, 下轨
        """
        middle = self.calculate_sma(data, period)
        std = data.rolling(window=period).std()

        upper = middle + (std * num_std)
        lower = middle - (std * num_std)

        return upper, middle, lower

    # ==================== 成交量指标 ====================

    def calculate_obv(self, df: pd.DataFrame) -> pd.Series:
        """
        能量潮（OBV）

        Args:
            df: 包含价格和成交量的DataFrame

        Returns:
            OBV序列
        """
        obv = pd.Series(index=df.index, dtype=float)
        obv.iloc[0] = df['volume'].iloc[0]

        for i in range(1, len(df)):
            if df['close'].iloc[i] > df['close'].iloc[i - 1]:
                obv.iloc[i] = obv.iloc[i - 1] + df['volume'].iloc[i]
            elif df['close'].iloc[i] < df['close'].iloc[i - 1]:
                obv.iloc[i] = obv.iloc[i - 1] - df['volume'].iloc[i]
            else:
                obv.iloc[i] = obv.iloc[i - 1]

        return obv

    def calculate_volume_ratio(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        """
        成交量比率

        Args:
            df: 包含成交量的DataFrame
            period: 周期

        Returns:
            成交量比率序列
        """
        return df['volume'] / df['volume'].rolling(window=period).mean()

    # ==================== 波动率指标 ====================

    def calculate_atr(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        """
        平均真实范围（ATR）

        Args:
            df: 包含OHLC数据的DataFrame
            period: 周期

        Returns:
            ATR序列
        """
        high_low = df['high'] - df['low']
        high_close = np.abs(df['high'] - df['close'].shift())
        low_close = np.abs(df['low'] - df['close'].shift())

        tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        atr = tr.rolling(window=period).mean()

        return atr

    def calculate_adx(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        """
        平均趋向指数（ADX）

        Args:
            df: 包含OHLC数据的DataFrame
            period: 周期

        Returns:
            ADX序列
        """
        # 计算方向性移动
        plus_dm = df['high'].diff()
        minus_dm = -df['low'].diff()

        plus_dm[plus_dm < 0] = 0
        minus_dm[minus_dm < 0] = 0

        # 计算真实范围
        tr = self.calculate_atr(df, 1)

        # 计算方向性指标
        plus_di = 100 * (plus_dm.rolling(window=period).mean() / tr.rolling(window=period).mean())
        minus_di = 100 * (minus_dm.rolling(window=period).mean() / tr.rolling(window=period).mean())

        # 计算ADX
        dx = 100 * np.abs(plus_di - minus_di) / (plus_di + minus_di)
        adx = dx.rolling(window=period).mean()

        return adx

    # ==================== 其他指标 ====================

    def calculate_williams_r(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        """
        威廉指标

        Args:
            df: 包含OHLC数据的DataFrame
            period: 周期

        Returns:
            Williams %R序列
        """
        high_max = df['high'].rolling(window=period).max()
        low_min = df['low'].rolling(window=period).min()

        wr = -100 * (high_max - df['close']) / (high_max - low_min)

        return wr

    def calculate_cci(self, df: pd.DataFrame, period: int = 20) -> pd.Series:
        """
        商品通道指数（CCI）

        Args:
            df: 包含OHLC数据的DataFrame
            period: 周期

        Returns:
            CCI序列
        """
        typical_price = (df['high'] + df['low'] + df['close']) / 3
        sma_tp = typical_price.rolling(window=period).mean()
        mean_deviation = typical_price.rolling(window=period).apply(
            lambda x: np.mean(np.abs(x - x.mean()))
        )

        cci = (typical_price - sma_tp) / (0.015 * mean_deviation)

        return cci

    def calculate_mfi(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        """
        资金流量指数（MFI）

        Args:
            df: 包含OHLCV数据的DataFrame
            period: 周期

        Returns:
            MFI序列
        """
        typical_price = (df['high'] + df['low'] + df['close']) / 3
        money_flow = typical_price * df['volume']

        positive_flow = pd.Series(0, index=df.index, dtype=float)
        negative_flow = pd.Series(0, index=df.index, dtype=float)

        for i in range(1, len(df)):
            if typical_price.iloc[i] > typical_price.iloc[i - 1]:
                positive_flow.iloc[i] = money_flow.iloc[i]
            else:
                negative_flow.iloc[i] = money_flow.iloc[i]

        positive_sum = positive_flow.rolling(window=period).sum()
        negative_sum = negative_flow.rolling(window=period).sum()

        mfi = 100 - (100 / (1 + positive_sum / negative_sum))

        return mfi

    # ==================== 主要分析方法 ====================

    def analyze(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        对数据框进行全面的技术分析

        Args:
            df: 包含OHLCV数据的DataFrame

        Returns:
            添加了技术指标的DataFrame
        """
        df = df.copy()

        # 计算移动平均线
        df = self.calculate_ma_system(df)

        # 计算MACD
        macd, signal, histogram = self.calculate_macd(df['close'])
        df['MACD'] = macd
        df['MACD_Signal'] = signal
        df['MACD_Histogram'] = histogram

        # 计算RSI
        df['RSI'] = self.calculate_rsi(df['close'])

        # 计算随机指标
        k, d = self.calculate_stochastic(df)
        df['K'] = k
        df['D'] = d

        # 计算布林带
        upper, middle, lower = self.calculate_bollinger_bands(df['close'])
        df['BB_Upper'] = upper
        df['BB_Middle'] = middle
        df['BB_Lower'] = lower

        # 计算成交量指标
        df['OBV'] = self.calculate_obv(df)
        df['Volume_Ratio'] = self.calculate_volume_ratio(df)

        # 计算ATR
        df['ATR'] = self.calculate_atr(df)

        # 计算ADX
        df['ADX'] = self.calculate_adx(df)

        # 计算Williams %R
        df['Williams_R'] = self.calculate_williams_r(df)

        # 计算CCI
        df['CCI'] = self.calculate_cci(df)

        # 计算MFI
        df['MFI'] = self.calculate_mfi(df)

        return df

    def analyze_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        分析数据框（analyze 的别名）

        Args:
            df: 包含OHLCV数据的DataFrame

        Returns:
            添加了技术指标的DataFrame
        """
        return self.analyze(df)

    def calculate_support_resistance(self, df: pd.DataFrame, window: int = 20) -> Dict:
        """
        计算支撑位和阻力位

        Args:
            df: 包含OHLC数据的DataFrame
            window: 窗口大小

        Returns:
            支撑位和阻力位字典
        """
        if len(df) < window:
            return {'support': [], 'resistance': []}

        high = df['high'].tail(window * 3)
        low = df['low'].tail(window * 3)
        close = df['close'].tail(window * 3)

        # 使用局部极值点
        from scipy.signal import argrelextrema

        # 找出局部最小值（支撑位）
        local_min_indices = argrelextrema(low.values, np.less, order=5)[0]
        support_levels = []
        if len(local_min_indices) > 0:
            support_levels = sorted(set(low.iloc[local_min_indices].values))

        # 找出局部最大值（阻力位）
        local_max_indices = argrelextrema(high.values, np.greater, order=5)[0]
        resistance_levels = []
        if len(local_max_indices) > 0:
            resistance_levels = sorted(set(high.iloc[local_max_indices].values))

        # 添加整数价位
        current_price = close.iloc[-1]
        round_levels = []
        for i in range(int(current_price * 0.9), int(current_price * 1.1), 5):
            if i % 10 == 0:  # 整10的价位
                round_levels.append(float(i))

        # 合并和过滤
        all_support = sorted(set(support_levels + [l for l in round_levels if l < current_price]))
        all_resistance = sorted(set(resistance_levels + [l for l in round_levels if l > current_price]))

        return {
            'support': all_support[-3:] if all_support else [],  # 最近的3个支撑位
            'resistance': all_resistance[:3] if all_resistance else []  # 最近的3个阻力位
        }

    def identify_patterns(self, df: pd.DataFrame) -> List[str]:
        """
        识别价格形态

        Args:
            df: 包含OHLC数据的DataFrame

        Returns:
            识别到的形态列表
        """
        patterns = []

        if len(df) < 50:
            return patterns

        # 获取最近的数据
        recent_data = df.tail(50)
        closes = recent_data['close'].values

        # 检查趋势
        ma20 = recent_data['MA20'].iloc[-1] if 'MA20' in recent_data.columns else closes[-20:].mean()
        ma50 = recent_data['MA50'].iloc[-1] if 'MA50' in recent_data.columns else closes.mean()

        current_price = closes[-1]

        # 金叉/死叉
        if 'MA20' in df.columns and 'MA50' in df.columns:
            ma20_prev = df['MA20'].iloc[-2]
            ma50_prev = df['MA50'].iloc[-2]

            if ma20 > ma50 and ma20_prev <= ma50_prev:
                patterns.append("金叉形态 - 短期均线上穿长期均线，看涨信号")
            elif ma20 < ma50 and ma20_prev >= ma50_prev:
                patterns.append("死叉形态 - 短期均线下穿长期均线，看跌信号")

        # 突破形态
        resistance = max(recent_data['high'].iloc[-20:-1])
        support = min(recent_data['low'].iloc[-20:-1])

        if current_price > resistance:
            patterns.append(f"突破阻力位 ${resistance:.2f}")
        elif current_price < support:
            patterns.append(f"跌破支撑位 ${support:.2f}")

        # 通道形态
        price_range = resistance - support
        if price_range < (current_price * 0.05):  # 5%范围内
            patterns.append("横盘整理 - 价格在狭窄区间内波动")

        # RSI背离
        if 'RSI' in df.columns:
            rsi_recent = df['RSI'].tail(10)
            price_recent = df['close'].tail(10)

            if not rsi_recent.empty and len(rsi_recent) == 10:
                # 价格创新高但RSI没有
                if price_recent.iloc[-1] > price_recent.iloc[0] and rsi_recent.iloc[-1] < rsi_recent.iloc[0]:
                    patterns.append("RSI顶背离 - 价格上涨但RSI下降，可能见顶")
                # 价格创新低但RSI没有
                elif price_recent.iloc[-1] < price_recent.iloc[0] and rsi_recent.iloc[-1] > rsi_recent.iloc[0]:
                    patterns.append("RSI底背离 - 价格下跌但RSI上升，可能见底")

        # MACD形态
        if 'MACD' in df.columns and 'MACD_Signal' in df.columns:
            macd = df['MACD'].iloc[-1]
            signal = df['MACD_Signal'].iloc[-1]
            macd_prev = df['MACD'].iloc[-2]
            signal_prev = df['MACD_Signal'].iloc[-2]

            if macd > signal and macd_prev <= signal_prev:
                patterns.append("MACD金叉 - MACD线上穿信号线，看涨")
            elif macd < signal and macd_prev >= signal_prev:
                patterns.append("MACD死叉 - MACD线下穿信号线，看跌")

        # 成交量形态
        if 'volume' in df.columns:
            recent_volume = df['volume'].tail(5).mean()
            avg_volume = df['volume'].tail(20).mean()

            if recent_volume > avg_volume * 2:
                if current_price > df['close'].iloc[-2]:
                    patterns.append("放量上涨 - 成交量增加，上涨动能强劲")
                else:
                    patterns.append("放量下跌 - 成交量增加，下跌动能强劲")

        return patterns if patterns else ["未发现明显形态"]

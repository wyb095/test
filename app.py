# app.py
"""
主应用程序 - Streamlit股票分析助手
提供完整的股票分析Web界面
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
import os
import asyncio
from typing import Dict, List, Optional
import traceback
import warnings

# 忽略某些警告
warnings.filterwarnings('ignore', category=FutureWarning)
warnings.filterwarnings('ignore', category=DeprecationWarning)

# 设置页面配置
st.set_page_config(
    page_title="股票分析助手",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 加载环境变量
from dotenv import load_dotenv

load_dotenv()

# 初始化session state
if 'selected_stock' not in st.session_state:
    st.session_state.selected_stock = 'AAPL'

if 'analysis_results' not in st.session_state:
    st.session_state.analysis_results = {}

if 'messages' not in st.session_state:
    st.session_state.messages = []


# 辅助函数：运行异步代码
def run_async(coro):
    """在Streamlit中运行异步代码"""
    loop = None
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop and loop.is_running():
        # 如果已经有运行的循环，创建新任务
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(asyncio.run, coro)
            return future.result()
    else:
        # 如果没有运行的循环，直接运行
        return asyncio.run(coro)


# 页面标题
st.title("📊 智能股票分析助手 v2.0")

# 侧边栏
with st.sidebar:
    st.header("⚙️ 设置")

    # 股票选择
    st.session_state.selected_stock = st.text_input(
        "股票代码",
        value=st.session_state.selected_stock,
        help="输入美股代码，如 AAPL, GOOGL, MSFT 等"
    ).upper()

    # 时间周期选择
    period = st.selectbox(
        "分析周期",
        ["1个月", "3个月", "6个月", "1年", "2年", "5年"],
        index=2
    )

    # API状态
    st.markdown("### 🔑 API 状态")
    if os.getenv("ALPHA_VANTAGE_API_KEY"):
        st.success("✅ Alpha Vantage API")
    else:
        st.error("❌ Alpha Vantage API")

    if os.getenv("NEWS_API_KEY"):
        st.success("✅ News API")
    else:
        st.warning("⚠️ News API (可选)")

    if os.getenv("OPENAI_API_KEY"):
        st.success("✅ OpenAI API")
    else:
        st.warning("⚠️ OpenAI API (可选)")

# 主要内容区域
tab1, tab2, tab3, tab4, tab5 = st.tabs(["📊 市场数据", "📈 技术分析", "📋 基本面分析", "📰 新闻动态", "🤖 AI助手"])

# Tab 1: 市场数据
with tab1:
    st.markdown(f"### {st.session_state.selected_stock} 实时行情")

    # 创建数据客户端
    from data.alpha_vantage_client import AlphaVantageClient

    av_client = AlphaVantageClient(os.getenv("ALPHA_VANTAGE_API_KEY"))

    # 获取期限对应的天数
    period_days = {
        "1个月": 30,
        "3个月": 90,
        "6个月": 180,
        "1年": 365,
        "2年": 730,
        "5年": 1825
    }
    days = period_days.get(period, 180)

    # 获取历史数据
    with st.spinner("加载市场数据..."):
        try:
            # 使用 Alpha Vantage 获取数据
            async def fetch_data():
                return await av_client.get_daily_prices(st.session_state.selected_stock, days)


            price_data = run_async(fetch_data())

            if price_data is not None and not price_data.empty:
                # 确保数据按日期排序
                price_data = price_data.sort_index()

                # 显示最新价格
                latest_price = price_data['close'].iloc[-1]
                prev_price = price_data['close'].iloc[-2] if len(price_data) > 1 else latest_price
                price_change = latest_price - prev_price
                price_change_pct = (price_change / prev_price) * 100

                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("最新价格", f"${latest_price:.2f}", f"{price_change:.2f} ({price_change_pct:+.2f}%)")
                with col2:
                    st.metric("开盘价", f"${price_data['open'].iloc[-1]:.2f}")
                with col3:
                    st.metric("最高价", f"${price_data['high'].iloc[-1]:.2f}")
                with col4:
                    st.metric("最低价", f"${price_data['low'].iloc[-1]:.2f}")

                # 创建价格图表
                st.markdown("#### 价格走势")

                # 添加移动平均线
                price_data['MA20'] = price_data['close'].rolling(window=20).mean()
                price_data['MA50'] = price_data['close'].rolling(window=50).mean()
                price_data['MA200'] = price_data['close'].rolling(window=200).mean()

                fig = go.Figure()

                # 添加K线图
                fig.add_trace(go.Candlestick(
                    x=price_data.index,
                    open=price_data['open'],
                    high=price_data['high'],
                    low=price_data['low'],
                    close=price_data['close'],
                    name='价格'
                ))

                # 添加移动平均线
                fig.add_trace(go.Scatter(
                    x=price_data.index,
                    y=price_data['MA20'],
                    name='MA20',
                    line=dict(color='orange', width=1)
                ))

                fig.add_trace(go.Scatter(
                    x=price_data.index,
                    y=price_data['MA50'],
                    name='MA50',
                    line=dict(color='blue', width=1)
                ))

                if len(price_data) >= 200:
                    fig.add_trace(go.Scatter(
                        x=price_data.index,
                        y=price_data['MA200'],
                        name='MA200',
                        line=dict(color='purple', width=1)
                    ))

                fig.update_layout(
                    title=f'{st.session_state.selected_stock} 价格走势',
                    yaxis_title='价格 ($)',
                    xaxis_title='日期',
                    height=500,
                    xaxis_rangeslider_visible=False
                )

                st.plotly_chart(fig, use_container_width=True)

                # 成交量图表
                st.markdown("#### 成交量")

                # 计算成交量颜色（涨绿跌红）
                colors = ['green' if price_data['close'].iloc[i] >= price_data['open'].iloc[i]
                          else 'red' for i in range(len(price_data))]

                fig_volume = go.Figure()
                fig_volume.add_trace(go.Bar(
                    x=price_data.index,
                    y=price_data['volume'],
                    marker_color=colors,
                    name='成交量'
                ))

                fig_volume.update_layout(
                    title=f'{st.session_state.selected_stock} 成交量',
                    yaxis_title='成交量',
                    xaxis_title='日期',
                    height=300
                )

                st.plotly_chart(fig_volume, use_container_width=True)

                # 统计信息
                st.markdown("#### 统计信息")
                col1, col2, col3 = st.columns(3)

                with col1:
                    st.write("**价格统计**")
                    st.write(f"- 期间最高: ${price_data['high'].max():.2f}")
                    st.write(f"- 期间最低: ${price_data['low'].min():.2f}")
                    st.write(f"- 平均价格: ${price_data['close'].mean():.2f}")
                    st.write(f"- 价格波动率: {price_data['close'].pct_change().std() * np.sqrt(252) * 100:.2f}%")

                with col2:
                    st.write("**成交量统计**")
                    st.write(f"- 平均成交量: {price_data['volume'].mean():,.0f}")
                    st.write(f"- 最大成交量: {price_data['volume'].max():,.0f}")
                    st.write(f"- 最小成交量: {price_data['volume'].min():,.0f}")
                    st.write(f"- 总成交量: {price_data['volume'].sum():,.0f}")

                with col3:
                    st.write("**收益统计**")
                    total_return = (price_data['close'].iloc[-1] / price_data['close'].iloc[0] - 1) * 100
                    st.write(f"- 期间收益: {total_return:+.2f}%")

                    # 计算夏普比率（简化版）
                    daily_returns = price_data['close'].pct_change().dropna()
                    sharpe = (daily_returns.mean() / daily_returns.std()) * np.sqrt(252)
                    st.write(f"- 夏普比率: {sharpe:.2f}")

                    # 最大回撤
                    cummax = (price_data['close'] / price_data['close'].iloc[0]).cummax()
                    drawdown = ((price_data['close'] / price_data['close'].iloc[0]) / cummax - 1) * 100
                    max_drawdown = drawdown.min()
                    st.write(f"- 最大回撤: {max_drawdown:.2f}%")

            else:
                st.error("无法获取股票数据，请检查股票代码是否正确")

        except Exception as e:
            st.error(f"获取市场数据时出错: {str(e)}")
            st.error(traceback.format_exc())

# Tab 2: 技术分析
with tab2:
    st.markdown(f"### {st.session_state.selected_stock} 技术分析")

    # 技术分析按钮
    if st.button("开始技术分析", key="tech_analysis_btn"):
        with st.spinner("执行技术分析..."):
            try:
                from analysis.technical_analysis import TechnicalAnalyzer

                analyzer = TechnicalAnalyzer()


                # 获取数据
                async def fetch_and_analyze():
                    # 获取价格数据
                    price_data = await av_client.get_daily_prices(st.session_state.selected_stock, days)

                    if price_data is None or price_data.empty:
                        return None

                    # 执行技术分析 - 使用 analyze 方法添加技术指标
                    price_data = analyzer.analyze(price_data)

                    # 生成交易信号
                    signals = {}

                    # MA信号
                    if 'MA20' in price_data.columns and 'MA50' in price_data.columns:
                        latest_price = price_data['close'].iloc[-1]
                        ma20 = price_data['MA20'].iloc[-1]
                        ma50 = price_data['MA50'].iloc[-1]

                        if latest_price > ma20 and ma20 > ma50:
                            signals['ma_signal'] = {'signal': '买入信号', 'strength': 80}
                        elif latest_price < ma20 and ma20 < ma50:
                            signals['ma_signal'] = {'signal': '卖出信号', 'strength': 80}
                        else:
                            signals['ma_signal'] = {'signal': '中性', 'strength': 50}

                    # RSI信号
                    if 'RSI' in price_data.columns:
                        current_rsi = price_data['RSI'].dropna().iloc[-1] if not price_data[
                            'RSI'].dropna().empty else 50
                        if current_rsi > 70:
                            signals['rsi_signal'] = {'signal': '超买', 'value': current_rsi}
                        elif current_rsi < 30:
                            signals['rsi_signal'] = {'signal': '超卖', 'value': current_rsi}
                        else:
                            signals['rsi_signal'] = {'signal': '中性', 'value': current_rsi}

                    # 成交量信号
                    if 'volume' in price_data.columns:
                        recent_volume = price_data['volume'].tail(5).mean()
                        avg_volume = price_data['volume'].mean()

                        if recent_volume > avg_volume * 1.5:
                            signals['volume_signal'] = {'signal': '成交量增加'}
                        elif recent_volume < avg_volume * 0.7:
                            signals['volume_signal'] = {'signal': '成交量减少'}
                        else:
                            signals['volume_signal'] = {'signal': '成交量正常'}

                    # 趋势判断
                    if len(price_data) > 20:
                        price_change = (price_data['close'].iloc[-1] / price_data['close'].iloc[-20] - 1) * 100
                        if price_change > 5:
                            signals['trend'] = {'direction': '上升趋势', 'strength': min(abs(price_change) * 5, 100)}
                        elif price_change < -5:
                            signals['trend'] = {'direction': '下降趋势', 'strength': min(abs(price_change) * 5, 100)}
                        else:
                            signals['trend'] = {'direction': '横盘整理', 'strength': 50}

                    # 计算支撑阻力位
                    support_resistance = analyzer.calculate_support_resistance(price_data)

                    # 识别形态
                    patterns = []
                    if hasattr(analyzer, 'identify_patterns'):
                        patterns = analyzer.identify_patterns(price_data)

                    return {
                        'price_data': price_data,
                        'signals': signals,
                        'patterns': patterns,
                        'support_resistance': support_resistance
                    }


                analysis_result = run_async(fetch_and_analyze())

                if analysis_result:
                    # 保存结果
                    st.session_state.analysis_results['technical'] = analysis_result

                    price_data = analysis_result['price_data']
                    signals = analysis_result['signals']
                    patterns = analysis_result['patterns']
                    support_resistance = analysis_result['support_resistance']

                    # 显示技术指标
                    st.markdown("#### 技术指标信号")

                    col1, col2, col3, col4 = st.columns(4)

                    with col1:
                        ma_signal = signals.get('ma_signal', {})
                        signal_text = ma_signal.get('signal', 'N/A')
                        signal_strength = ma_signal.get('strength', 0)
                        color = "green" if "买入" in signal_text else "red" if "卖出" in signal_text else "gray"
                        st.markdown(f"**移动平均线信号**")
                        st.markdown(
                            f"<span style='color: {color}; font-size: 20px;'>■</span> {signal_text} ({signal_strength:.0f}%)",
                            unsafe_allow_html=True)

                    with col2:
                        if 'RSI' in price_data.columns:
                            current_rsi = price_data['RSI'].dropna().iloc[-1] if not price_data[
                                'RSI'].dropna().empty else 50
                            rsi_signal = signals.get('rsi_signal', {})
                            signal_text = rsi_signal.get('signal', 'N/A')
                            st.markdown(f"**RSI ({current_rsi:.1f})**")

                            color = "red" if current_rsi > 70 else "green" if current_rsi < 30 else "gray"
                            st.markdown(f"<span style='color: {color}; font-size: 20px;'>■</span> {signal_text}",
                                        unsafe_allow_html=True)

                    with col3:
                        volume_signal = signals.get('volume_signal', {})
                        signal_text = volume_signal.get('signal', 'N/A')
                        st.markdown(f"**成交量信号**")
                        color = "green" if "增加" in signal_text else "red" if "减少" in signal_text else "gray"
                        st.markdown(f"<span style='color: {color}; font-size: 20px;'>■</span> {signal_text}",
                                    unsafe_allow_html=True)

                    with col4:
                        trend_signal = signals.get('trend', {})
                        signal_text = trend_signal.get('direction', 'N/A')
                        signal_strength = trend_signal.get('strength', 0)
                        st.markdown(f"**趋势方向**")
                        color = "green" if "上升" in signal_text else "red" if "下降" in signal_text else "gray"
                        st.markdown(
                            f"<span style='color: {color}; font-size: 20px;'>■</span> {signal_text} ({signal_strength:.0f}%)",
                            unsafe_allow_html=True)

                    # 形态识别
                    if patterns:
                        st.markdown("#### 形态识别")
                        for pattern in patterns:
                            st.info(f"📊 发现形态: {pattern}")

                    # 支撑位和阻力位
                    st.markdown("#### 支撑位与阻力位")
                    col1, col2 = st.columns(2)

                    with col1:
                        st.write("**支撑位**")
                        if support_resistance.get('support'):
                            for level in support_resistance['support'][:3]:  # 显示前3个
                                st.write(f"- ${level:.2f}")
                        else:
                            st.write("暂无明显支撑位")

                    with col2:
                        st.write("**阻力位**")
                        if support_resistance.get('resistance'):
                            for level in support_resistance['resistance'][:3]:  # 显示前3个
                                st.write(f"- ${level:.2f}")
                        else:
                            st.write("暂无明显阻力位")

                    # 技术分析图表
                    st.markdown("#### 技术分析图表")

                    # 创建子图
                    from plotly.subplots import make_subplots

                    fig = make_subplots(
                        rows=3, cols=1,
                        shared_xaxes=True,
                        vertical_spacing=0.05,
                        subplot_titles=(f'{st.session_state.selected_stock} 价格与移动平均线', 'RSI', '成交量'),
                        row_heights=[0.5, 0.25, 0.25]
                    )

                    # 价格和移动平均线
                    fig.add_trace(
                        go.Candlestick(
                            x=price_data.index,
                            open=price_data['open'],
                            high=price_data['high'],
                            low=price_data['low'],
                            close=price_data['close'],
                            name='价格'
                        ),
                        row=1, col=1
                    )

                    # 添加移动平均线
                    if 'MA20' in price_data.columns:
                        fig.add_trace(
                            go.Scatter(x=price_data.index, y=price_data['MA20'],
                                       name='MA20', line=dict(color='orange', width=1)),
                            row=1, col=1
                        )

                    if 'MA50' in price_data.columns:
                        fig.add_trace(
                            go.Scatter(x=price_data.index, y=price_data['MA50'],
                                       name='MA50', line=dict(color='blue', width=1)),
                            row=1, col=1
                        )

                    # 添加支撑位和阻力位线
                    if support_resistance.get('support'):
                        for level in support_resistance['support'][:2]:
                            fig.add_hline(y=level, line_dash="dash", line_color="green",
                                          opacity=0.5, row=1, col=1)

                    if support_resistance.get('resistance'):
                        for level in support_resistance['resistance'][:2]:
                            fig.add_hline(y=level, line_dash="dash", line_color="red",
                                          opacity=0.5, row=1, col=1)

                    # RSI
                    if 'RSI' in price_data.columns:
                        fig.add_trace(
                            go.Scatter(x=price_data.index, y=price_data['RSI'],
                                       name='RSI', line=dict(color='purple')),
                            row=2, col=1
                        )

                        # RSI 超买超卖线
                        fig.add_hline(y=70, line_dash="dash", line_color="red",
                                      opacity=0.5, row=2, col=1)
                        fig.add_hline(y=30, line_dash="dash", line_color="green",
                                      opacity=0.5, row=2, col=1)

                    # 成交量
                    colors = ['green' if price_data['close'].iloc[i] >= price_data['open'].iloc[i]
                              else 'red' for i in range(len(price_data))]

                    fig.add_trace(
                        go.Bar(x=price_data.index, y=price_data['volume'],
                               marker_color=colors, name='成交量'),
                        row=3, col=1
                    )

                    # 更新布局
                    fig.update_layout(
                        height=800,
                        showlegend=True,
                        xaxis_rangeslider_visible=False
                    )

                    fig.update_yaxes(title_text="价格 ($)", row=1, col=1)
                    fig.update_yaxes(title_text="RSI", row=2, col=1)
                    fig.update_yaxes(title_text="成交量", row=3, col=1)

                    st.plotly_chart(fig, use_container_width=True)

                else:
                    st.error("无法执行技术分析，请检查数据")

            except Exception as e:
                st.error(f"技术分析时出错: {str(e)}")
                st.error(traceback.format_exc())

# Tab 3: 基本面分析
with tab3:
    st.markdown(f"### {st.session_state.selected_stock} 基本面分析")

    # 基本面分析按钮
    if st.button("开始基本面分析", key="fundamental_analysis_btn"):
        with st.spinner("获取财务数据..."):
            try:
                from analysis.fundamental_analysis import FundamentalAnalyzer

                analyzer = FundamentalAnalyzer()


                # 获取公司概况
                async def fetch_and_analyze_fundamental():
                    overview = await av_client.get_company_overview(st.session_state.selected_stock)

                    if not overview:
                        st.warning("无法获取公司数据，可能是API限制或股票代码错误")
                        return None

                    # 分析数据
                    analysis = analyzer.analyze_company_overview(overview)

                    # 计算估值状态
                    sector = overview.get('Sector', '').lower()
                    if 'technology' in sector or 'tech' in sector:
                        industry_key = 'technology'
                    elif 'financial' in sector or 'bank' in sector:
                        industry_key = 'financial'
                    elif 'health' in sector or 'medical' in sector:
                        industry_key = 'healthcare'
                    elif 'consumer' in sector or 'retail' in sector:
                        industry_key = 'consumer'
                    elif 'energy' in sector or 'oil' in sector:
                        industry_key = 'energy'
                    else:
                        industry_key = 'technology'  # 默认

                    # 获取行业基准
                    benchmark = analyzer.industry_benchmarks.get(industry_key, {})

                    # 计算估值状态
                    valuation = {}
                    pe_ratio = float(overview.get('PERatio', 0) or 0)
                    pb_ratio = float(overview.get('PriceToBookRatio', 0) or 0)
                    peg_ratio = float(overview.get('PEGRatio', 0) or 0)
                    ps_ratio = float(overview.get('PriceToSalesRatioTTM', 0) or 0)

                    # PE状态
                    if pe_ratio > 0:
                        pe_benchmark = benchmark.get('pe_ratio', 20)
                        if pe_ratio < pe_benchmark * 0.8:
                            pe_status = "低估"
                        elif pe_ratio > pe_benchmark * 1.2:
                            pe_status = "高估"
                        else:
                            pe_status = "合理"
                    else:
                        pe_status = "N/A"

                    # PB状态
                    if pb_ratio > 0:
                        pb_benchmark = benchmark.get('pb_ratio', 3)
                        if pb_ratio < pb_benchmark * 0.8:
                            pb_status = "低估"
                        elif pb_ratio > pb_benchmark * 1.2:
                            pb_status = "高估"
                        else:
                            pb_status = "合理"
                    else:
                        pb_status = "N/A"

                    # PEG状态
                    if peg_ratio > 0:
                        if peg_ratio < 1:
                            peg_status = "低估"
                        elif peg_ratio > 2:
                            peg_status = "高估"
                        else:
                            peg_status = "合理"
                    else:
                        peg_status = "N/A"

                    # PS状态
                    if ps_ratio > 0:
                        if ps_ratio < 1:
                            ps_status = "低估"
                        elif ps_ratio > 3:
                            ps_status = "高估"
                        else:
                            ps_status = "合理"
                    else:
                        ps_status = "N/A"

                    valuation = {
                        'pe_ratio': pe_ratio,
                        'pe_status': pe_status,
                        'pb_ratio': pb_ratio,
                        'pb_status': pb_status,
                        'peg_ratio': peg_ratio,
                        'peg_status': peg_status,
                        'ps_ratio': ps_ratio,
                        'ps_status': ps_status
                    }

                    analysis['valuation'] = valuation

                    return {
                        'overview': overview,
                        'analysis': analysis
                    }


                analysis_result = run_async(fetch_and_analyze_fundamental())

                if analysis_result:
                    # 保存结果
                    st.session_state.analysis_results['fundamental'] = analysis_result

                    overview = analysis_result['overview']
                    analysis = analysis_result['analysis']

                    # 公司基本信息
                    st.markdown("#### 公司概况")
                    col1, col2 = st.columns(2)

                    with col1:
                        st.write(f"**公司名称**: {overview.get('Name', 'N/A')}")
                        st.write(f"**行业**: {overview.get('Industry', 'N/A')}")
                        st.write(f"**板块**: {overview.get('Sector', 'N/A')}")
                        st.write(f"**交易所**: {overview.get('Exchange', 'N/A')}")

                    with col2:
                        market_cap = overview.get('MarketCapitalization', '0')
                        if market_cap != 'None' and market_cap:
                            market_cap_b = float(market_cap) / 1e9
                            st.write(f"**市值**: ${market_cap_b:.2f}B")
                        else:
                            st.write(f"**市值**: N/A")
                        st.write(f"**员工数**: {overview.get('FullTimeEmployees', 'N/A')}")
                        st.write(f"**财年结束**: {overview.get('FiscalYearEnd', 'N/A')}")
                        st.write(f"**货币**: {overview.get('Currency', 'N/A')}")

                    # 估值指标
                    st.markdown("#### 估值指标")
                    col1, col2, col3, col4 = st.columns(4)

                    valuation = analysis.get('valuation', {})

                    with col1:
                        pe = valuation.get('pe_ratio', 0)
                        pe_status = valuation.get('pe_status', 'N/A')
                        st.metric("市盈率 (P/E)", f"{pe:.2f}", pe_status)

                    with col2:
                        pb = valuation.get('pb_ratio', 0)
                        pb_status = valuation.get('pb_status', 'N/A')
                        st.metric("市净率 (P/B)", f"{pb:.2f}", pb_status)

                    with col3:
                        peg = valuation.get('peg_ratio', 0)
                        peg_status = valuation.get('peg_status', 'N/A')
                        st.metric("PEG", f"{peg:.2f}", peg_status)

                    with col4:
                        ps = valuation.get('ps_ratio', 0)
                        ps_status = valuation.get('ps_status', 'N/A')
                        st.metric("市销率 (P/S)", f"{ps:.2f}", ps_status)

                    # 盈利能力指标
                    st.markdown("#### 盈利能力")
                    col1, col2, col3, col4 = st.columns(4)

                    profitability = analysis.get('profitability_metrics', {})

                    with col1:
                        profit_margin = profitability.get('profit_margin', 0)
                        st.metric("净利率", f"{profit_margin:.1%}")

                    with col2:
                        operating_margin = profitability.get('operating_margin', 0)
                        st.metric("营业利润率", f"{operating_margin:.1%}")

                    with col3:
                        roe = profitability.get('roe', 0)
                        st.metric("ROE", f"{roe:.1%}")

                    with col4:
                        roa = profitability.get('roa', 0)
                        st.metric("ROA", f"{roa:.1%}")

                    # 成长性指标
                    st.markdown("#### 成长性指标")
                    col1, col2, col3, col4 = st.columns(4)

                    with col1:
                        revenue_growth = overview.get('QuarterlyRevenueGrowthYOY', 'N/A')
                        if revenue_growth and revenue_growth != 'None' and revenue_growth != 'N/A':
                            try:
                                revenue_growth = float(revenue_growth)
                                st.metric("季度营收增长", f"{revenue_growth:.1%}")
                            except (ValueError, TypeError):
                                st.metric("季度营收增长", "N/A")
                        else:
                            st.metric("季度营收增长", "N/A")

                    with col2:
                        earnings_growth = overview.get('QuarterlyEarningsGrowthYOY', 'N/A')
                        if earnings_growth and earnings_growth != 'None' and earnings_growth != 'N/A':
                            try:
                                earnings_growth = float(earnings_growth)
                                st.metric("季度盈利增长", f"{earnings_growth:.1%}")
                            except (ValueError, TypeError):
                                st.metric("季度盈利增长", "N/A")
                        else:
                            st.metric("季度盈利增长", "N/A")

                    with col3:
                        eps = profitability.get('eps', 0)
                        st.metric("每股收益 (EPS)", f"${eps:.2f}")

                    with col4:
                        div_yield = float(overview.get('DividendYield', 0) or 0)
                        st.metric("股息率", f"{div_yield:.2%}")

                    # 公司描述
                    st.markdown("#### 公司简介")
                    description = overview.get('Description', 'N/A')
                    if description and description != 'None':
                        st.write(description)
                    else:
                        st.write("暂无公司简介")

                else:
                    st.warning("无法获取基本面数据")

            except Exception as e:
                st.error(f"基本面分析时出错: {str(e)}")
                st.error(traceback.format_exc())

# Tab 4: 新闻动态
with tab4:
    st.markdown(f"### {st.session_state.selected_stock} 新闻动态")

    if os.getenv("NEWS_API_KEY"):
        from data.news_client import NewsAPIClient

        news_client = NewsAPIClient(os.getenv("NEWS_API_KEY"))

        # 新闻筛选器
        col1, col2 = st.columns(2)
        with col1:
            news_days = st.slider("查看过去几天的新闻", 1, 30, 7)
        with col2:
            news_sort = st.selectbox("排序方式", ["相关性", "时间", "热度"])
            sort_map = {"相关性": "relevancy", "时间": "publishedAt", "热度": "popularity"}

        # 获取新闻
        if st.button("获取最新新闻", key="fetch_news_btn"):
            with st.spinner("获取新闻中..."):
                try:
                    # 获取公司名称
                    async def fetch_company_info():
                        overview = await av_client.get_company_overview(st.session_state.selected_stock)
                        return overview.get('Name', '') if overview else ''


                    company_name = run_async(fetch_company_info())


                    # 获取新闻（注意：get_stock_news 是异步方法）
                    async def fetch_news():
                        async with news_client:
                            return await news_client.get_stock_news(
                                st.session_state.selected_stock,
                                company_name,
                                days_back=news_days
                            )


                    news = run_async(fetch_news())

                    # 处理新闻数据 - get_stock_news 可能返回 dict 或 list
                    if isinstance(news, dict):
                        articles = news.get('articles', [])
                    elif isinstance(news, list):
                        articles = news
                    else:
                        articles = []


                    # 修复：使用异步方式调用 analyze_sentiment
                    async def analyze_news_sentiment(articles_list):
                        async with news_client:
                            return await news_client.analyze_sentiment(articles_list)


                    sentiment = run_async(analyze_news_sentiment(articles))

                    # 显示情感分析结果
                    st.markdown("#### 新闻情感分析")
                    col1, col2, col3, col4 = st.columns(4)

                    with col1:
                        st.metric("总新闻数", sentiment.get('total_articles', 0))

                    with col2:
                        positive_count = sentiment.get('positive_count', 0)
                        total = sentiment.get('total_articles', 1)
                        positive_ratio = positive_count / total if total > 0 else 0
                        st.metric("正面新闻", positive_count, f"{positive_ratio:.1%}")

                    with col3:
                        negative_count = sentiment.get('negative_count', 0)
                        negative_ratio = negative_count / total if total > 0 else 0
                        st.metric("负面新闻", negative_count, f"{negative_ratio:.1%}")

                    with col4:
                        avg_sentiment = sentiment.get('sentiment_score', 0)
                        sentiment_label = "正面" if avg_sentiment > 0.1 else "负面" if avg_sentiment < -0.1 else "中性"
                        st.metric("平均情感", f"{avg_sentiment:.2f}", sentiment_label)

                    # 显示新闻列表
                    st.markdown("#### 最新新闻")

                    if articles:
                        for article in articles[:10]:  # 显示前10条
                            with st.expander(f"📰 {article.get('title', 'N/A')}"):
                                col1, col2 = st.columns([3, 1])

                                with col1:
                                    st.write(f"**来源**: {article.get('source', {}).get('name', 'N/A')}")
                                    st.write(f"**时间**: {article.get('publishedAt', 'N/A')}")

                                    description = article.get('description', '')
                                    if description:
                                        st.write(f"**摘要**: {description}")

                                    url = article.get('url', '')
                                    if url:
                                        st.markdown(f"[阅读全文]({url})")

                                with col2:
                                    # 单条新闻的情感分析
                                    from textblob import TextBlob

                                    text = f"{article.get('title', '')} {article.get('description', '')}"
                                    blob = TextBlob(text)
                                    polarity = blob.sentiment.polarity

                                    if polarity > 0.1:
                                        st.success(f"情感: 正面 ({polarity:.2f})")
                                    elif polarity < -0.1:
                                        st.error(f"情感: 负面 ({polarity:.2f})")
                                    else:
                                        st.info(f"情感: 中性 ({polarity:.2f})")
                    else:
                        st.info("未找到相关新闻")

                except Exception as e:
                    st.error(f"获取新闻时出错: {str(e)}")
                    st.error(traceback.format_exc())
    else:
        st.warning("未配置News API，无法获取新闻")
        st.info("请在.env文件中配置NEWS_API_KEY")

# Tab 5: AI助手
with tab5:
    st.markdown("### 🤖 AI智能分析助手")

    # 初始化Agent（修复导入问题）
    agent_initialized = False

    if os.getenv("OPENAI_API_KEY"):
        try:
            # 尝试导入必要的模块
            try:
                from langchain_openai import ChatOpenAI
                from tools.agent_builder import StockAnalysisAgent

                if 'agent' not in st.session_state:
                    with st.spinner("初始化AI助手..."):
                        st.session_state.agent = StockAnalysisAgent()
                        st.success("AI助手已就绪！")
                        agent_initialized = True
                else:
                    agent_initialized = True

            except ImportError as e:
                st.error("缺少必要的依赖包，请安装：")
                st.code("pip install langchain langchain-openai openai")
                st.session_state.agent = None

        except Exception as e:
            st.error(f"初始化AI助手失败: {str(e)}")
            st.info("请确保已正确配置OpenAI API密钥并安装必要的依赖")
            st.session_state.agent = None
    else:
        st.warning("未配置OpenAI API密钥")
        st.info("""
        ### 如何配置OpenAI API密钥

        1. 在项目根目录创建 `.env` 文件
        2. 添加以下内容:
        ```
        OPENAI_API_KEY=your-api-key-here
        ```
        3. 安装必要的依赖:
        ```bash
        pip install langchain langchain-openai openai
        ```
        4. 重启应用
        """)
        st.session_state.agent = None

    # 聊天界面
    if agent_initialized and st.session_state.get('agent'):
        # 显示聊天历史
        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

        # 输入框
        if prompt := st.chat_input(f"询问关于 {st.session_state.selected_stock} 的问题..."):
            # 添加用户消息
            st.session_state.messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)

            # 获取AI响应
            with st.chat_message("assistant"):
                with st.spinner("思考中..."):
                    try:
                        # 构建包含股票信息的prompt
                        full_prompt = f"""
                        用户正在分析股票: {st.session_state.selected_stock}

                        已有分析结果:
                        - 技术分析: {'已完成' if 'technical' in st.session_state.analysis_results else '未进行'}
                        - 基本面分析: {'已完成' if 'fundamental' in st.session_state.analysis_results else '未进行'}

                        用户问题: {prompt}
                        """

                        response = run_async(st.session_state.agent.analyze(
                            st.session_state.selected_stock,
                            full_prompt,
                            st.session_state.analysis_results
                        ))

                        st.markdown(response)
                        st.session_state.messages.append({"role": "assistant", "content": response})

                    except Exception as e:
                        st.error(f"AI助手错误: {str(e)}")
                        st.error("请确保API密钥有效并有足够的额度")

    elif not os.getenv("OPENAI_API_KEY"):
        st.info("AI助手需要OpenAI API密钥才能工作")
    else:
        st.warning("AI助手未能成功初始化，请检查配置和依赖")

# 页脚
st.markdown("---")
st.markdown("📊 股票分析助手 v2.0 | 数据来源: Alpha Vantage, News API")
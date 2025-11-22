import streamlit as st
import pandas as pd
import yfinance as yf
from datetime import datetime, timedelta
import plotly.graph_objects as go

st.set_page_config(
    page_title="股票分析助手",
    page_icon="📈",
    layout="wide"
)

st.title("📈 智能股票分析助手（简化版）")

# 侧边栏
with st.sidebar:
    st.header("设置")
    
    # 股票选择
    symbol = st.text_input("股票代码", value="AAPL").upper()
    
    # 时间范围
    period = st.selectbox(
        "时间范围",
        options=["1mo", "3mo", "6mo", "1y", "2y", "5y"],
        index=3
    )
    
    # 分析按钮
    analyze_btn = st.button("开始分析", type="primary")

# 主界面
if analyze_btn and symbol:
    try:
        # 获取数据
        with st.spinner(f"正在获取 {symbol} 数据..."):
            stock = yf.Ticker(symbol)
            hist = stock.history(period=period)
            info = stock.info
        
        if hist.empty:
            st.error(f"无法获取 {symbol} 的数据，请检查股票代码")
        else:
            # 显示基本信息
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("当前价格", f"${hist['Close'].iloc[-1]:.2f}")
            
            with col2:
                change = hist['Close'].iloc[-1] - hist['Close'].iloc[-2]
                change_pct = (change / hist['Close'].iloc[-2]) * 100
                st.metric("日涨跌", f"${change:.2f}", f"{change_pct:.2f}%")
            
            with col3:
                st.metric("成交量", f"{hist['Volume'].iloc[-1]:,.0f}")
            
            with col4:
                st.metric("市值", f"${info.get('marketCap', 0)/1e9:.2f}B")
            
            # K线图
            st.subheader("价格走势")
            fig = go.Figure(data=[go.Candlestick(
                x=hist.index,
                open=hist['Open'],
                high=hist['High'],
                low=hist['Low'],
                close=hist['Close']
            )])
            fig.update_layout(height=500)
            st.plotly_chart(fig, use_container_width=True)
            
            # 成交量
            st.subheader("成交量")
            fig_vol = go.Figure()
            fig_vol.add_trace(go.Bar(x=hist.index, y=hist['Volume']))
            fig_vol.update_layout(height=200)
            st.plotly_chart(fig_vol, use_container_width=True)
            
            # 基本信息表格
            st.subheader("公司信息")
            company_info = {
                "公司名称": info.get('longName', 'N/A'),
                "行业": info.get('industry', 'N/A'),
                "市盈率(PE)": f"{info.get('trailingPE', 0):.2f}",
                "市净率(PB)": f"{info.get('priceToBook', 0):.2f}",
                "股息率": f"{info.get('dividendYield', 0)*100:.2f}%" if info.get('dividendYield') else 'N/A',
                "52周最高": f"${info.get('fiftyTwoWeekHigh', 0):.2f}",
                "52周最低": f"${info.get('fiftyTwoWeekLow', 0):.2f}",
            }
            
            col1, col2 = st.columns(2)
            items = list(company_info.items())
            with col1:
                for k, v in items[:4]:
                    st.write(f"**{k}:** {v}")
            with col2:
                for k, v in items[4:]:
                    st.write(f"**{k}:** {v}")
            
    except Exception as e:
        st.error(f"分析出错: {str(e)}")
        st.info("请检查股票代码是否正确，或稍后重试")

else:
    st.info("👈 请在侧边栏输入股票代码并点击'开始分析'")
    
    # 显示热门股票
    st.subheader("热门股票")
    popular_stocks = {
        "AAPL": "苹果",
        "MSFT": "微软", 
        "GOOGL": "谷歌",
        "AMZN": "亚马逊",
        "TSLA": "特斯拉",
        "NVDA": "英伟达"
    }
    
    cols = st.columns(3)
    for i, (sym, name) in enumerate(popular_stocks.items()):
        with cols[i % 3]:
            if st.button(f"{sym} - {name}"):
                st.session_state['selected_stock'] = sym
                st.rerun()

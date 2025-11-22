from datetime import datetime, timedelta
import pandas as pd

def format_number(num, decimal_places=2):
    """格式化数字"""
    if num is None:
        return "N/A"
    if abs(num) >= 1e9:
        return f"{num/1e9:.{decimal_places}f}B"
    elif abs(num) >= 1e6:
        return f"{num/1e6:.{decimal_places}f}M"
    elif abs(num) >= 1e3:
        return f"{num/1e3:.{decimal_places}f}K"
    else:
        return f"{num:.{decimal_places}f}"

def get_date_range(days_back=30):
    """获取日期范围"""
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days_back)
    return start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d')

def validate_symbol(symbol):
    """验证股票代码"""
    if not symbol:
        return False
    # 简单验证：1-5个字母
    return symbol.isalpha() and 1 <= len(symbol) <= 5

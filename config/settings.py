# config/settings.py
"""
全局配置管理模块
"""

import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv
import sys
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(BASE_DIR))
# 加载环境变量
load_dotenv()

class Settings:
    """全局配置类"""
    
    # 项目根目录
    BASE_DIR = Path(__file__).parent.parent
    
    # API配置
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    ALPHA_VANTAGE_API_KEY = os.getenv("ALPHA_VANTAGE_API_KEY")
    NEWS_API_KEY = os.getenv("NEWS_API_KEY")
    
    # RAG配置
    RAG_WORKING_DIR = os.getenv("RAG_WORKING_DIR", "./rag_storage")
    OUTPUT_DIR = os.getenv("OUTPUT_DIR", "./output")
    PARSER = os.getenv("PARSER", "mineru")
    PARSE_METHOD = os.getenv("PARSE_METHOD", "auto")
    
    # 数据存储配置
    DATA_STORAGE_DIR = BASE_DIR / "data_storage"
    MARKET_DATA_DIR = DATA_STORAGE_DIR / "market_data"
    NEWS_DATA_DIR = DATA_STORAGE_DIR / "news_data"
    REPORTS_DIR = DATA_STORAGE_DIR / "reports"
    
    # 缓存配置
    CACHE_ENABLED = os.getenv("CACHE_ENABLED", "true").lower() == "true"
    CACHE_TTL = int(os.getenv("CACHE_TTL", "3600"))  # 缓存时间（秒）
    
    # API限流配置
    ALPHA_VANTAGE_RATE_LIMIT = 5  # 每分钟请求数
    NEWS_API_RATE_LIMIT = 500  # 每天请求数
    
    # 模型配置
    LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
    VISION_MODEL = os.getenv("VISION_MODEL", "gpt-4o")
    EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-large")
    EMBEDDING_DIM = 3072
    MAX_TOKEN_SIZE = 8192
    
    # 分析参数
    DEFAULT_ANALYSIS_PERIOD = "1y"  # 默认分析周期
    TECHNICAL_INDICATORS = [
        "RSI", "MACD", "BBANDS", "SMA", "EMA", 
        "STOCH", "ADX", "ATR", "OBV", "MFI"
    ]
    
    # Streamlit配置
    STREAMLIT_THEME = "dark"
    PAGE_TITLE = "智能股票分析助手"
    PAGE_ICON = "📈"
    
    @classmethod
    def validate(cls):
        """验证必要的配置是否存在"""
        errors = []
        
        if not cls.OPENAI_API_KEY:
            errors.append("缺少 OPENAI_API_KEY")
        if not cls.ALPHA_VANTAGE_API_KEY:
            errors.append("缺少 ALPHA_VANTAGE_API_KEY")
        if not cls.NEWS_API_KEY:
            errors.append("缺少 NEWS_API_KEY")
        
        if errors:
            raise ValueError(f"配置错误: {', '.join(errors)}")
        
        # 创建必要的目录
        for dir_path in [cls.DATA_STORAGE_DIR, cls.MARKET_DATA_DIR, 
                         cls.NEWS_DATA_DIR, cls.REPORTS_DIR,
                         cls.RAG_WORKING_DIR, cls.OUTPUT_DIR]:
            Path(dir_path).mkdir(parents=True, exist_ok=True)
    
    @classmethod
    def get_stock_cache_path(cls, symbol: str) -> Path:
        """获取股票数据缓存路径"""
        return cls.MARKET_DATA_DIR / f"{symbol}_cache.json"
    
    @classmethod
    def get_news_cache_path(cls, query: str) -> Path:
        """获取新闻数据缓存路径"""
        safe_query = "".join(c if c.isalnum() else "_" for c in query)
        return cls.NEWS_DATA_DIR / f"{safe_query}_news.json"

# 初始化时验证配置
settings = Settings()

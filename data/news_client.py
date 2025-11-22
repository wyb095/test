# data/news_client.py
"""
News API客户端
用于获取和分析股票相关新闻
"""

import asyncio
import aiohttp
from typing import Dict, List, Optional
from datetime import datetime, timedelta
import json
from pathlib import Path
from textblob import TextBlob
import re


class NewsAPIClient:
    """News API客户端"""

    def __init__(self, api_key: str):
        """
        初始化News API客户端

        Args:
            api_key: News API密钥
        """
        self.api_key = api_key
        self.base_url = "https://newsapi.org/v2"
        self.session = None
        self.cache_dir = Path("data_storage/news_data")
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    async def __aenter__(self):
        """异步上下文管理器入口"""
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器退出"""
        if self.session:
            await self.session.close()

    async def _make_request(self, endpoint: str, params: Dict) -> Dict:
        """
        发送API请求

        Args:
            endpoint: API端点
            params: 请求参数

        Returns:
            响应数据
        """
        if not self.session:
            self.session = aiohttp.ClientSession()

        # 添加API密钥到headers
        headers = {
            'X-Api-Key': self.api_key,
            'User-Agent': 'StockAnalysisBot/1.0'
        }

        try:
            url = f"{self.base_url}/{endpoint}"
            async with self.session.get(url, params=params, headers=headers) as response:
                if response.status == 200:
                    return await response.json()
                elif response.status == 429:
                    # 速率限制
                    return {
                        'status': 'error',
                        'message': 'API rate limit exceeded. Please try again later.',
                        'articles': []
                    }
                elif response.status == 401:
                    return {
                        'status': 'error',
                        'message': 'Invalid API key',
                        'articles': []
                    }
                else:
                    text = await response.text()
                    return {
                        'status': 'error',
                        'message': f'API request failed with status {response.status}: {text}',
                        'articles': []
                    }
        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'articles': []
            }

    def _get_cache_key(self, endpoint: str, params: Dict) -> str:
        """生成缓存键"""
        # 移除API密钥
        clean_params = {k: v for k, v in params.items() if k != 'apiKey'}
        params_str = '_'.join([f"{k}_{v}" for k, v in sorted(clean_params.items())])
        # 清理特殊字符
        params_str = re.sub(r'[^\w\-_]', '_', params_str)
        return f"{endpoint}_{params_str}.json"

    async def _get_cached_data(self, cache_key: str, max_age_hours: int = 1) -> Optional[Dict]:
        """获取缓存数据"""
        cache_file = self.cache_dir / cache_key

        if cache_file.exists():
            # 检查缓存是否过期
            file_age = datetime.now() - datetime.fromtimestamp(cache_file.stat().st_mtime)
            if file_age < timedelta(hours=max_age_hours):
                with open(cache_file, 'r', encoding='utf-8') as f:
                    return json.load(f)

        return None

    async def _save_to_cache(self, cache_key: str, data: Dict):
        """保存到缓存"""
        cache_file = self.cache_dir / cache_key
        with open(cache_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    async def get_stock_news(self, symbol: str, company_name: str = None,
                             days_back: int = 7, language: str = 'en') -> Dict:
        """
        获取股票相关新闻

        Args:
            symbol: 股票代码
            company_name: 公司名称（可选）
            days_back: 获取过去多少天的新闻
            language: 语言

        Returns:
            新闻数据
        """
        # 构建搜索查询
        # 优先使用公司名称，如果没有则使用股票代码
        if company_name:
            # 处理公司名称，提取关键词
            # 例如 "Apple Inc." -> "Apple"
            query = company_name.split()[0] if ' ' in company_name else company_name
        else:
            query = symbol

        # 计算日期范围
        to_date = datetime.now()
        from_date = to_date - timedelta(days=days_back)

        params = {
            'q': query,
            'from': from_date.strftime('%Y-%m-%d'),
            'to': to_date.strftime('%Y-%m-%d'),
            'language': language,
            'sortBy': 'publishedAt',
            'pageSize': 100  # 获取最多100条新闻
        }

        # 生成缓存键
        cache_key = self._get_cache_key('everything', params)

        # 尝试从缓存获取
        cached_data = await self._get_cached_data(cache_key)
        if cached_data:
            return cached_data

        # 请求API
        response = await self._make_request('everything', params)

        # 处理响应
        if response.get('status') == 'ok':
            # 过滤相关新闻
            filtered_articles = []
            for article in response.get('articles', []):
                # 检查标题和描述中是否包含相关关键词
                title = article.get('title') or ''
                description = article.get('description') or ''

                # 安全地转换为小写
                title = title.lower() if title else ''
                description = description.lower() if description else ''

                # 使用更宽松的匹配条件
                query_lower = query.lower() if query else ''
                symbol_lower = symbol.lower() if symbol else ''

                if (query_lower in title or query_lower in description or
                        symbol_lower in title or symbol_lower in description):
                    filtered_articles.append(article)

            result = {
                'status': 'ok',
                'totalResults': len(filtered_articles),
                'articles': filtered_articles[:20]  # 限制返回20条最相关的
            }

            # 保存到缓存
            await self._save_to_cache(cache_key, result)

            return result
        else:
            return response

    async def get_top_headlines(self, category: str = 'business',
                                country: str = 'us') -> Dict:
        """
        获取头条新闻

        Args:
            category: 类别（business, technology等）
            country: 国家代码

        Returns:
            头条新闻数据
        """
        params = {
            'category': category,
            'country': country,
            'pageSize': 20
        }

        # 生成缓存键
        cache_key = self._get_cache_key('top-headlines', params)

        # 尝试从缓存获取
        cached_data = await self._get_cached_data(cache_key, max_age_hours=0.5)
        if cached_data:
            return cached_data

        # 请求API
        response = await self._make_request('top-headlines', params)

        # 保存到缓存
        if response.get('status') == 'ok':
            await self._save_to_cache(cache_key, response)

        return response

    async def search_news(self, query: str, from_date: str = None,
                          to_date: str = None, sort_by: str = 'relevancy') -> Dict:
        """
        搜索新闻

        Args:
            query: 搜索查询
            from_date: 开始日期（YYYY-MM-DD）
            to_date: 结束日期（YYYY-MM-DD）
            sort_by: 排序方式（relevancy, popularity, publishedAt）

        Returns:
            搜索结果
        """
        params = {
            'q': query,
            'sortBy': sort_by,
            'pageSize': 50
        }

        if from_date:
            params['from'] = from_date
        if to_date:
            params['to'] = to_date

        # 请求API
        response = await self._make_request('everything', params)

        return response

    async def analyze_sentiment(self, articles: List[Dict]) -> Dict:
        """
        分析新闻情感

        Args:
            articles: 新闻文章列表

        Returns:
            情感分析结果
        """
        if not articles:
            return {
                'overall_sentiment': 'NEUTRAL',
                'sentiment_score': 0,
                'positive_count': 0,
                'negative_count': 0,
                'neutral_count': 0,
                'sentiment_distribution': {}
            }

        sentiments = []
        positive_count = 0
        negative_count = 0
        neutral_count = 0

        for article in articles:
            # 合并标题和描述进行分析
            text = f"{article.get('title', '')} {article.get('description', '')}"

            # 使用TextBlob进行情感分析
            blob = TextBlob(text)
            polarity = blob.sentiment.polarity

            sentiments.append(polarity)

            if polarity > 0.1:
                positive_count += 1
            elif polarity < -0.1:
                negative_count += 1
            else:
                neutral_count += 1

        # 计算平均情感分数
        avg_sentiment = sum(sentiments) / len(sentiments) if sentiments else 0

        # 确定整体情感
        if avg_sentiment > 0.2:
            overall = 'VERY_POSITIVE'
        elif avg_sentiment > 0.05:
            overall = 'POSITIVE'
        elif avg_sentiment < -0.2:
            overall = 'VERY_NEGATIVE'
        elif avg_sentiment < -0.05:
            overall = 'NEGATIVE'
        else:
            overall = 'NEUTRAL'

        return {
            'overall_sentiment': overall,
            'sentiment_score': avg_sentiment,
            'positive_count': positive_count,
            'negative_count': negative_count,
            'neutral_count': neutral_count,
            'total_articles': len(articles),
            'sentiment_distribution': {
                'positive': positive_count / len(articles) * 100 if articles else 0,
                'negative': negative_count / len(articles) * 100 if articles else 0,
                'neutral': neutral_count / len(articles) * 100 if articles else 0
            }
        }

    async def get_market_sentiment(self, symbols: List[str], days_back: int = 7) -> Dict:
        """
        获取市场整体情感

        Args:
            symbols: 股票代码列表
            days_back: 分析过去多少天的新闻

        Returns:
            市场情感分析
        """
        all_sentiments = {}

        for symbol in symbols:
            news = await self.get_stock_news(symbol, days_back=days_back)
            if news.get('status') == 'ok' and news.get('articles'):
                sentiment = await self.analyze_sentiment(news['articles'])
                all_sentiments[symbol] = sentiment

        # 计算整体市场情感
        if all_sentiments:
            avg_score = sum(s['sentiment_score'] for s in all_sentiments.values()) / len(all_sentiments)

            if avg_score > 0.1:
                market_sentiment = 'BULLISH'
            elif avg_score < -0.1:
                market_sentiment = 'BEARISH'
            else:
                market_sentiment = 'NEUTRAL'
        else:
            market_sentiment = 'NO_DATA'
            avg_score = 0

        return {
            'market_sentiment': market_sentiment,
            'average_score': avg_score,
            'individual_sentiments': all_sentiments
        }

    async def get_trending_topics(self, category: str = 'business') -> List[str]:
        """
        获取趋势话题

        Args:
            category: 新闻类别

        Returns:
            趋势话题列表
        """
        headlines = await self.get_top_headlines(category=category)

        topics = []
        if headlines.get('status') == 'ok':
            # 从标题中提取关键词
            for article in headlines.get('articles', [])[:10]:
                title = article.get('title', '')
                # 简单的关键词提取（实际应用中可以使用更复杂的NLP方法）
                words = title.split()
                for word in words:
                    if len(word) > 5 and word.isalpha():
                        topics.append(word.lower())

        # 去重并返回前10个
        return list(set(topics))[:10]


# 使用示例
async def test_news_client():
    """测试新闻客户端"""
    from config.settings import settings

    async with NewsAPIClient(settings.NEWS_API_KEY) as client:
        # 获取苹果公司新闻
        print("获取AAPL新闻...")
        news = await client.get_stock_news("AAPL", "Apple Inc", days_back=7)

        if news.get('status') == 'ok':
            print(f"找到 {news['totalResults']} 条新闻")

            # 显示前3条
            for i, article in enumerate(news['articles'][:3], 1):
                print(f"\n{i}. {article['title']}")
                print(f"   来源: {article['source']['name']}")
                print(f"   时间: {article['publishedAt']}")

            # 情感分析
            print("\n进行情感分析...")
            sentiment = await client.analyze_sentiment(news['articles'])
            print(f"整体情感: {sentiment['overall_sentiment']}")
            print(f"情感分数: {sentiment['sentiment_score']:.3f}")
            print(
                f"正面: {sentiment['positive_count']}, 负面: {sentiment['negative_count']}, 中性: {sentiment['neutral_count']}")
        else:
            print(f"获取新闻失败: {news.get('message', 'Unknown error')}")


if __name__ == "__main__":
    asyncio.run(test_news_client())
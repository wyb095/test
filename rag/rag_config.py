# config/rag_config.py
"""
RAG-Anything配置模块
用于配置和初始化RAG系统
"""

from typing import Optional, Callable
from pathlib import Path
from raganything import RAGAnything, RAGAnythingConfig
from lightrag.llm.openai import openai_complete_if_cache, openai_embed
from lightrag.utils import EmbeddingFunc
import os

class RAGSystemConfig:
    """RAG系统配置类"""
    
    def __init__(self, api_key: str, base_url: Optional[str] = None):
        """
        初始化RAG配置
        
        Args:
            api_key: OpenAI API密钥
            base_url: API基础URL（可选）
        """
        self.api_key = api_key
        self.base_url = base_url or "https://api.openai.com/v1"
        self.working_dir = "./rag_storage"
        self.output_dir = "./output"
        
        # 创建必要的目录
        Path(self.working_dir).mkdir(parents=True, exist_ok=True)
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)
    
    def create_llm_model_func(self) -> Callable:
        """创建LLM模型函数"""
        def llm_model_func(prompt, system_prompt=None, history_messages=[], **kwargs):
            return openai_complete_if_cache(
                "gpt-4o-mini",
                prompt,
                system_prompt=system_prompt,
                history_messages=history_messages,
                api_key=self.api_key,
                base_url=self.base_url,
                **kwargs,
            )
        return llm_model_func
    
    def create_vision_model_func(self) -> Callable:
        """创建视觉模型函数"""
        def vision_model_func(
            prompt, system_prompt=None, history_messages=[], 
            image_data=None, messages=None, **kwargs
        ):
            # 处理多模态VLM增强查询
            if messages:
                return openai_complete_if_cache(
                    "gpt-4o",
                    "",
                    system_prompt=None,
                    history_messages=[],
                    messages=messages,
                    api_key=self.api_key,
                    base_url=self.base_url,
                    **kwargs,
                )
            # 处理单图像格式
            elif image_data:
                return openai_complete_if_cache(
                    "gpt-4o",
                    "",
                    system_prompt=None,
                    history_messages=[],
                    messages=[
                        {"role": "system", "content": system_prompt}
                        if system_prompt
                        else None,
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": prompt},
                                {
                                    "type": "image_url",
                                    "image_url": {
                                        "url": f"data:image/jpeg;base64,{image_data}"
                                    },
                                },
                            ],
                        }
                        if image_data
                        else {"role": "user", "content": prompt},
                    ],
                    api_key=self.api_key,
                    base_url=self.base_url,
                    **kwargs,
                )
            # 纯文本格式
            else:
                return self.create_llm_model_func()(
                    prompt, system_prompt, history_messages, **kwargs
                )
        
        return vision_model_func
    
    def create_embedding_func(self) -> EmbeddingFunc:
        """创建嵌入函数"""
        return EmbeddingFunc(
            embedding_dim=3072,
            max_token_size=8192,
            func=lambda texts: openai_embed(
                texts,
                model="text-embedding-3-large",
                api_key=self.api_key,
                base_url=self.base_url,
            ),
        )
    
    def create_rag_instance(self) -> RAGAnything:
        """
        创建配置好的RAG实例
        
        Returns:
            配置完成的RAGAnything实例
        """
        # 创建RAGAnything配置
        config = RAGAnythingConfig(
            working_dir=self.working_dir,
            parser="mineru",  # 使用MinerU解析器
            parse_method="auto",  # 自动选择解析方法
            enable_image_processing=True,  # 启用图像处理（处理K线图等）
            enable_table_processing=True,  # 启用表格处理（财务数据表）
            enable_equation_processing=True,  # 启用公式处理（财务公式）
        )
        
        # 初始化RAGAnything
        rag = RAGAnything(
            config=config,
            llm_model_func=self.create_llm_model_func(),
            vision_model_func=self.create_vision_model_func(),
            embedding_func=self.create_embedding_func(),
        )
        
        return rag

class FinancialRAGManager:
    """金融RAG管理器"""
    
    def __init__(self, rag_instance: RAGAnything):
        """
        初始化金融RAG管理器
        
        Args:
            rag_instance: RAGAnything实例
        """
        self.rag = rag_instance
        self.processed_documents = {}  # 存储已处理的文档信息
    
    async def process_financial_report(self, file_path: str, symbol: str) -> Dict:
        """
        处理财务报告
        
        Args:
            file_path: 报告文件路径
            symbol: 股票代码
        
        Returns:
            处理结果
        """
        output_dir = f"./output/{symbol}_reports"
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        # 处理文档
        result = await self.rag.process_document_complete(
            file_path=file_path,
            output_dir=output_dir,
            parse_method="auto",
            parser="mineru",
            display_stats=True,
            doc_id=f"{symbol}_report_{Path(file_path).stem}"
        )
        
        # 记录处理信息
        self.processed_documents[symbol] = {
            'file_path': file_path,
            'output_dir': output_dir,
            'processed_at': datetime.now().isoformat(),
            'doc_id': f"{symbol}_report_{Path(file_path).stem}"
        }
        
        return result
    
    async def query_financial_insights(self, symbol: str, query: str, 
                                      mode: str = "hybrid") -> str:
        """
        查询财务洞察
        
        Args:
            symbol: 股票代码
            query: 查询内容
            mode: 查询模式 (hybrid, local, global, naive)
        
        Returns:
            查询结果
        """
        # 构建增强的查询提示
        enhanced_query = f"""
        股票代码: {symbol}
        查询问题: {query}
        
        请基于已处理的财务文档，提供专业的分析和洞察。
        如果涉及数据，请引用具体的数字和来源。
        """
        
        result = await self.rag.aquery(enhanced_query, mode=mode)
        return result
    
    async def analyze_financial_charts(self, symbol: str, chart_path: str, 
                                      analysis_type: str = "technical") -> str:
        """
        分析财务图表
        
        Args:
            symbol: 股票代码
            chart_path: 图表路径
            analysis_type: 分析类型 (technical, trend, pattern)
        
        Returns:
            分析结果
        """
        import base64
        from PIL import Image
        import io
        
        # 读取并编码图像
        with open(chart_path, 'rb') as f:
            image_data = base64.b64encode(f.read()).decode()
        
        # 构建分析提示
        analysis_prompts = {
            'technical': f"请对{symbol}的这个技术图表进行专业分析，识别关键的支撑位、阻力位和趋势。",
            'trend': f"请分析{symbol}这个图表中的趋势方向、动能和可能的转折点。",
            'pattern': f"请识别{symbol}图表中的技术形态（如头肩顶、三角形、旗形等）并解释其含义。"
        }
        
        prompt = analysis_prompts.get(analysis_type, analysis_prompts['technical'])
        
        # 使用多模态查询
        result = await self.rag.aquery_with_multimodal(
            prompt,
            multimodal_content=[{
                "type": "image",
                "img_path": chart_path,
                "image_caption": [f"{symbol} 技术分析图表"],
                "image_footnote": [f"分析时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}"]
            }],
            mode="hybrid"
        )
        
        return result
    
    async def analyze_financial_tables(self, symbol: str, table_data: str, 
                                      table_type: str = "income_statement") -> str:
        """
        分析财务表格
        
        Args:
            symbol: 股票代码
            table_data: 表格数据（Markdown格式）
            table_type: 表格类型 (income_statement, balance_sheet, cash_flow)
        
        Returns:
            分析结果
        """
        table_descriptions = {
            'income_statement': "损益表",
            'balance_sheet': "资产负债表",
            'cash_flow': "现金流量表"
        }
        
        # 构建查询
        query = f"""
        请分析{symbol}的{table_descriptions.get(table_type, '财务')}数据，
        重点关注：
        1. 关键财务指标的变化趋势
        2. 财务健康状况评估
        3. 潜在的风险和机会
        4. 与行业平均水平的对比（如果可能）
        """
        
        # 使用多模态查询分析表格
        result = await self.rag.aquery_with_multimodal(
            query,
            multimodal_content=[{
                "type": "table",
                "table_body": table_data,
                "table_caption": [f"{symbol} {table_descriptions.get(table_type, '财务')}数据"],
                "table_footnote": [f"数据来源: Alpha Vantage API"]
            }],
            mode="hybrid"
        )
        
        return result
    
    async def build_knowledge_base(self, documents: List[Dict]) -> None:
        """
        构建知识库
        
        Args:
            documents: 文档列表，每个文档包含 'type', 'content', 'metadata'
        """
        content_list = []
        
        for doc in documents:
            doc_type = doc.get('type')
            content = doc.get('content')
            metadata = doc.get('metadata', {})
            
            if doc_type == 'text':
                content_list.append({
                    "type": "text",
                    "text": content,
                    "page_idx": metadata.get('page', 0)
                })
            elif doc_type == 'image':
                content_list.append({
                    "type": "image",
                    "img_path": content,
                    "image_caption": metadata.get('caption', []),
                    "image_footnote": metadata.get('footnote', []),
                    "page_idx": metadata.get('page', 0)
                })
            elif doc_type == 'table':
                content_list.append({
                    "type": "table",
                    "table_body": content,
                    "table_caption": metadata.get('caption', []),
                    "table_footnote": metadata.get('footnote', []),
                    "page_idx": metadata.get('page', 0)
                })
            elif doc_type == 'equation':
                content_list.append({
                    "type": "equation",
                    "latex": content,
                    "text": metadata.get('description', ''),
                    "page_idx": metadata.get('page', 0)
                })
        
        # 插入内容到知识库
        if content_list:
            await self.rag.insert_content_list(
                content_list=content_list,
                file_path="financial_knowledge_base.md",
                doc_id=f"kb_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                display_stats=True
            )

# 使用示例
async def test_rag_system():
    """测试RAG系统"""
    from config.settings import settings
    import asyncio
    from datetime import datetime
    
    # 初始化RAG配置
    rag_config = RAGSystemConfig(
        api_key=settings.OPENAI_API_KEY,
        base_url=settings.OPENAI_BASE_URL
    )
    
    # 创建RAG实例
    rag_instance = rag_config.create_rag_instance()
    
    # 创建金融RAG管理器
    manager = FinancialRAGManager(rag_instance)
    
    # 示例：处理财务报告（如果有的话）
    # await manager.process_financial_report("path/to/report.pdf", "AAPL")
    
    # 示例：构建知识库
    sample_documents = [
        {
            'type': 'text',
            'content': 'Apple Inc. reported record revenue of $117.2 billion in Q1 2024.',
            'metadata': {'page': 0}
        },
        {
            'type': 'table',
            'content': """
            | Metric | Q1 2024 | Q1 2023 | Change |
            |--------|---------|---------|--------|
            | Revenue | $117.2B | $111.4B | +5.2% |
            | Net Income | $29.8B | $28.1B | +6.0% |
            | EPS | $1.88 | $1.75 | +7.4% |
            """,
            'metadata': {
                'caption': ['Apple Financial Results'],
                'footnote': ['Source: Apple Q1 2024 Earnings Report']
            }
        }
    ]
    
    await manager.build_knowledge_base(sample_documents)
    
    # 查询测试
    result = await manager.query_financial_insights(
        "AAPL",
        "What are the key financial highlights from the latest data?",
        mode="hybrid"
    )
    
    print("RAG Query Result:")
    print(result)

if __name__ == "__main__":
    import asyncio
    asyncio.run(test_rag_system())

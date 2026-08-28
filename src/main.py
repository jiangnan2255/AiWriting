"""
文章写作助手主程序
整合所有组件，提供完整的文章写作功能
"""
import os
import sys
import asyncio
import logging
import argparse
from datetime import datetime
from typing import Dict, Any

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import yaml
    from dotenv import load_dotenv
except ImportError as e:
    print(f"缺少必需的库: {e}")
    print("请运行: pip install -r requirements.txt")
    sys.exit(1)

# 导入项目组件
from src.embeddings import BGEM3Embeddings
from src.llm import DeepSeekLLM
from src.vector_store import QdrantVectorStore
from src.data_sources import LocalFileSource, YoudaoNoteSource
from src.graph import create_article_writing_workflow
from src.sync import DataSyncOrchestrator

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ArticleWritingAssistant:
    """
    文章写作助手主类

    整合所有组件，提供统一的接口
    """

    def __init__(self, config_path: str = "config.yaml"):
        """
        初始化文章写作助手

        Args:
            config_path: 配置文件路径
        """
        # 加载环境变量
        load_dotenv()

        # 加载配置
        self.config = self._load_config(config_path)

        # 初始化组件
        self.embeddings = None
        self.llm = None
        self.vector_store = None
        self.workflow = None
        self.sync_orchestrator = None
        self.initialization_error = None

        logger.info("文章写作助手初始化完成")

    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """
        加载配置文件

        Args:
            config_path: 配置文件路径

        Returns:
            配置字典
        """
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            logger.info(f"配置加载成功: {config_path}")
            return config
        except FileNotFoundError:
            logger.warning(f"配置文件不存在: {config_path}，使用默认配置")
            return self._get_default_config()
        except Exception as e:
            logger.error(f"加载配置失败: {e}，使用默认配置")
            return self._get_default_config()

    def _get_default_config(self) -> Dict[str, Any]:
        """获取默认配置"""
        return {
            'app': {
                'name': '文章写作助手',
                'version': '1.0.0'
            },
            'vector_store': {
                'url': 'http://localhost:6333',
                'collection_name': 'article_assistant'
            },
            'embeddings': {
                'model_name': 'BAAI/bge-m3',
                'use_fp16': False,
                'device': 'cpu'
            },
            'llm': {
                'temperature': 0.7,
                'max_tokens': 2000
            },
            'workflow': {
                'max_refinement_iterations': 3,
                'max_outline_sections': 10
            }
        }

    def initialize_components(self):
        """初始化所有组件"""
        try:
            self.initialization_error = None
            logger.info("开始初始化组件...")

            # 1. 初始化嵌入模型
            logger.info("1. 初始化 BGE-M3 嵌入模型...")
            embedding_config = self.config.get('embeddings', {})
            use_fp16_env = os.getenv('USE_FP16')
            self.embeddings = BGEM3Embeddings(
                model_name=os.getenv(
                    'EMBEDDING_MODEL',
                    embedding_config.get('model_name', 'BAAI/bge-m3')
                ),
                use_fp16=(
                    use_fp16_env.lower() == 'true'
                    if use_fp16_env is not None
                    else embedding_config.get('use_fp16', False)
                ),
                device=os.getenv(
                    'EMBEDDING_DEVICE',
                    embedding_config.get('device', 'cpu')
                )
            )

            # 2. 初始化 LLM
            logger.info("2. 初始化 DeepSeek LLM...")
            llm_config = self.config.get('llm', {})
            self.llm = DeepSeekLLM(
                api_key=llm_config.get('api_key') or os.getenv('DEEPSEEK_API_KEY'),
                base_url=llm_config.get('base_url', 'https://api.deepseek.com/v1'),
                model=llm_config.get('model', 'deepseek-chat'),
                temperature=llm_config.get('temperature', 0.7),
                max_tokens=llm_config.get('max_tokens', 2000)
            )

            # 3. 初始化向量存储
            logger.info("3. 初始化 Qdrant 向量存储...")
            vector_config = self.config.get('vector_store', {})
            self.vector_store = QdrantVectorStore(
                url=os.getenv(
                    'QDRANT_URL',
                    vector_config.get('url', 'http://localhost:6333')
                ),
                collection_name=os.getenv(
                    'QDRANT_COLLECTION',
                    vector_config.get('collection_name', 'article_assistant')
                ),
                embeddings=self.embeddings,
                vector_size=vector_config.get('vector_size', 1024)
            )

            # 4. 初始化工作流
            logger.info("4. 初始化文章写作工作流...")
            workflow_config = self.config.get('workflow', {})
            self.workflow = create_article_writing_workflow(
                vector_store=self.vector_store,
                llm=self.llm,
                **workflow_config
            )

            # 5. 初始化数据同步编排器
            logger.info("5. 初始化数据同步编排器...")
            self.sync_orchestrator = DataSyncOrchestrator(
                vector_store=self.vector_store,
                data_sources_config=self.config.get('data_sources', {})
            )

            logger.info("所有组件初始化完成！")
            return True

        except Exception as e:
            self.initialization_error = str(e)
            logger.exception("组件初始化失败")
            return False

    async def write_article(
        self,
        topic: str,
        doc_type: str = "blog",
        user_requirements: str = "",
        use_knowledge: bool = True
    ) -> Dict[str, Any]:
        """
        写文章

        Args:
            topic: 文章主题
            doc_type: 文档类型
            user_requirements: 用户要求

        Returns:
            写作结果
        """
        try:
            logger.info(f"开始写文章: {topic}")

            # 运行工作流
            final_state = await self.workflow.run(
                topic=topic,
                doc_type=doc_type,
                user_requirements=user_requirements,
                use_knowledge=use_knowledge
            )

            # 处理返回数据的格式转换
            # 确保 outline 是列表格式
            outline = final_state.get('outline')
            if outline:
                if isinstance(outline, str):
                    # 如果 outline 是字符串，转换为单元素列表
                    outline = [{"section": "大纲", "content": outline}]
                elif not isinstance(outline, list):
                    outline = [outline]
            else:
                outline = []

            # 处理 messages - 将字典列表转换为字符串列表
            messages = final_state.get('messages', [])
            processed_messages = []
            if messages:
                for msg in messages:
                    if isinstance(msg, dict):
                        # 如果是字典，提取内容
                        content = msg.get('content', msg.get('message', str(msg)))
                        processed_messages.append(content)
                    else:
                        processed_messages.append(str(msg))

            # 返回结果
            sources = self._format_knowledge_sources(
                final_state.get('knowledge_results', [])
            )
            return {
                'success': final_state['current_stage'] == 'completed',
                'topic': topic,
                'doc_type': doc_type,
                'final_content': final_state.get('final_content'),
                'outline': outline,
                'metadata': final_state.get('final_metadata', {}),
                'sources': sources,
                'messages': processed_messages,
                'error': final_state.get('error_message')
            }

        except Exception as e:
            logger.error(f"写文章失败: {e}")
            return {
                'success': False,
                'error': str(e),
                'topic': topic
            }

    @staticmethod
    def _format_knowledge_sources(results) -> list:
        """把向量检索结果转换为可直接展示的来源摘要。"""
        sources = []
        for result in results or []:
            metadata = result.get('metadata', {}) or {}
            sources.append({
                'document_id': str(result.get('id', '')),
                'title': str(metadata.get('title') or '未命名文档'),
                'excerpt': str(result.get('content', ''))[:300],
                'score': float(result.get('score', 0.0)),
                'file_path': metadata.get('file_path') or None
            })
        return sources

    async def revise_article(
        self,
        content: str,
        instruction: str,
        topic: str = "",
        use_knowledge: bool = True,
        preserve_facts: bool = True
    ) -> Dict[str, Any]:
        """根据用户反馈修改文章，并可继续参考本地知识库。"""
        try:
            knowledge_results = []
            context = ""
            if use_knowledge:
                query = f"{topic} {instruction}".strip() or content[:300]
                knowledge_results = self.vector_store.search(query=query, top_k=5)
                context = "\n\n".join(
                    f"来源：{item.get('metadata', {}).get('title', '未命名文档')}\n"
                    f"{item.get('content', '')[:1200]}"
                    for item in knowledge_results
                )

            effective_instruction = instruction
            if preserve_facts:
                effective_instruction += (
                    "\n必须保留原文已有事实、数字和引用的含义；"
                    "不得添加知识库中没有依据的新事实。"
                )

            revised_content = await self.llm.refine_content(
                content=content,
                feedback=effective_instruction,
                context=context
            )

            return {
                'success': True,
                'article': revised_content,
                'sources': self._format_knowledge_sources(knowledge_results),
                'error': None
            }
        except Exception as e:
            logger.error(f"修改文章失败: {e}")
            return {
                'success': False,
                'article': None,
                'sources': [],
                'error': str(e)
            }

    async def sync_data(self, source: str = None):
        """
        同步数据

        Args:
            source: 指定数据源，None 表示同步所有

        Returns:
            同步结果
        """
        try:
            logger.info(f"开始同步数据: {source or '所有源'}")

            result = await self.sync_orchestrator.sync(source)

            return {
                'success': True,
                'result': result
            }

        except Exception as e:
            logger.error(f"数据同步失败: {e}")
            return {
                'success': False,
                'error': str(e)
            }

    def get_vector_store_stats(self) -> Dict[str, Any]:
        """
        获取向量存储统计信息

        Returns:
            统计信息
        """
        try:
            return self.vector_store.get_collection_info()
        except Exception as e:
            logger.error(f"获取统计信息失败: {e}")
            return {'error': str(e)}

    def interactive_mode(self):
        """交互模式"""
        print("=" * 60)
        print(f"📝 {self.config['app']['name']} v{self.config['app']['version']}")
        print("=" * 60)

        while True:
            try:
                print("\n请选择操作:")
                print("1. 写文章")
                print("2. 同步数据")
                print("3. 查看统计")
                print("4. 退出")

                choice = input("\n请输入选项 (1-4): ").strip()

                if choice == '1':
                    self._interactive_write_article()
                elif choice == '2':
                    self._interactive_sync_data()
                elif choice == '3':
                    self._interactive_show_stats()
                elif choice == '4':
                    print("再见！")
                    break
                else:
                    print("无效选项，请重新输入")

            except KeyboardInterrupt:
                print("\n\n再见！")
                break
            except Exception as e:
                logger.error(f"交互模式出错: {e}")
                print(f"出错: {e}")

    def _interactive_write_article(self):
        """交互式写文章"""
        print("\n--- 写文章 ---")

        topic = input("请输入文章主题: ").strip()
        if not topic:
            print("主题不能为空")
            return

        doc_type = input("请输入文档类型 (blog/tutorial/technical/article): ").strip()
        if not doc_type:
            doc_type = "blog"

        requirements = input("请输入特殊要求 (可选): ").strip()

        print(f"\n正在为 '{topic}' 写文章...")

        # 异步运行
        result = asyncio.run(self.write_article(
            topic=topic,
            doc_type=doc_type,
            user_requirements=requirements
        ))

        if result['success']:
            print("\n✅ 文章生成完成！")
            print(f"\n{result['final_content']}")
        else:
            print(f"\n❌ 文章生成失败: {result['error']}")

    def _interactive_sync_data(self):
        """交互式数据同步"""
        print("\n--- 数据同步 ---")

        print("可用的数据源:")
        sources = self.sync_orchestrator.get_available_sources()
        for i, source in enumerate(sources, 1):
            print(f"{i}. {source}")

        choice = input("\n请选择要同步的数据源 (输入数字或'all'): ").strip()

        if choice.lower() == 'all':
            source = None
        else:
            try:
                source_index = int(choice) - 1
                if 0 <= source_index < len(sources):
                    source = sources[source_index]
                else:
                    print("无效选项")
                    return
            except ValueError:
                print("无效输入")
                return

        print(f"\n正在同步数据: {source or '所有源'}...")

        result = asyncio.run(self.sync_data(source))

        if result['success']:
            print("\n✅ 数据同步完成！")
            print(f"同步结果: {result['result']}")
        else:
            print(f"\n❌ 数据同步失败: {result['error']}")

    def _interactive_show_stats(self):
        """交互式显示统计"""
        print("\n--- 系统统计 ---")

        stats = self.get_vector_store_stats()

        if 'error' not in stats:
            print(f"集合名称: {stats['name']}")
            print(f"文档数量: {stats['document_count']}")
            print(f"向量维度: {stats['vector_size']}")
            print(f"距离度量: {stats['distance']}")
            print(f"状态: {stats['status']}")
        else:
            print(f"获取统计失败: {stats['error']}")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='文章写作助手')
    parser.add_argument('--config', default='config.yaml', help='配置文件路径')
    parser.add_argument('--mode', choices=['interactive', 'cli'], default='interactive',
                        help='运行模式')
    parser.add_argument('--topic', help='文章主题 (CLI模式)')
    parser.add_argument('--doc-type', default='blog', help='文档类型 (CLI模式)')
    parser.add_argument('--requirements', default='', help='用户要求 (CLI模式)')
    parser.add_argument('--sync', action='store_true', help='同步数据')
    parser.add_argument('--stats', action='store_true', help='显示统计信息')

    args = parser.parse_args()

    try:
        # 创建助手实例
        assistant = ArticleWritingAssistant(config_path=args.config)

        # 初始化组件
        if not assistant.initialize_components():
            print("组件初始化失败，请检查配置和依赖")
            sys.exit(1)

        # 根据模式执行
        if args.mode == 'interactive':
            assistant.interactive_mode()
        else:  # CLI mode
            if args.stats:
                stats = assistant.get_vector_store_stats()
                print(json.dumps(stats, indent=2, ensure_ascii=False))
            elif args.sync:
                result = asyncio.run(assistant.sync_data())
                print(json.dumps(result, indent=2, ensure_ascii=False))
            elif args.topic:
                result = asyncio.run(assistant.write_article(
                    topic=args.topic,
                    doc_type=args.doc_type,
                    user_requirements=args.requirements
                ))
                print(json.dumps(result, indent=2, ensure_ascii=False))
            else:
                parser.print_help()

    except KeyboardInterrupt:
        print("\n\n程序被用户中断")
        sys.exit(0)
    except Exception as e:
        logger.error(f"程序运行出错: {e}")
        print(f"错误: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

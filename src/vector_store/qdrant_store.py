"""
Qdrant 向量数据库封装
提供文档存储、检索和管理功能
"""
import uuid
import logging
from typing import List, Dict, Any, Optional, Union
from datetime import datetime

try:
    from qdrant_client import QdrantClient
    from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue
    from qdrant_client.http import models
except ImportError:
    raise ImportError(
        "请安装 qdrant-client: pip install qdrant-client"
    )

try:
    # LangChain 1.x 使用 langchain_core
    from langchain_core.documents import Document
    # 尝试新的导入路径
    try:
        from langchain_qdrant import QdrantVectorStore as LangchainQdrant
    except ImportError:
        # 回退到旧路径（如果存在）
        from langchain_community.vectorstores import Qdrant as LangchainQdrant
except ImportError as e:
    raise ImportError(
        f"请安装 langchain 和 langchain-qdrant: pip install langchain langchain-qdrant (错误: {e})"
    )

logger = logging.getLogger(__name__)


class QdrantStorageError(RuntimeError):
    """Qdrant 的持久化目录或 RocksDB 状态不可用。"""


class QdrantVectorStore:
    """
    Qdrant 向量数据库的封装

    功能：
    - 文档存储和索引
    - 相似性搜索
    - 过滤查询
    - 批量操作
    - 集合管理
    """

    def __init__(
        self,
        url: str = "http://localhost:6333",
        collection_name: str = "article_assistant",
        embeddings=None,
        vector_size: int = 1024,
        recreate_collection: bool = False
    ):
        """
        初始化 Qdrant 向量数据库

        Args:
            url: Qdrant 服务地址
            collection_name: 集合名称
            embeddings: 嵌入模型实例
            vector_size: 向量维度（默认为 BGE-M3 的 1024）
            recreate_collection: 是否重建集合
        """
        self.url = url
        self.collection_name = collection_name
        self.embeddings = embeddings
        self.vector_size = vector_size

        # 初始化 Qdrant 客户端
        try:
            self.client = QdrantClient(url=url)
            logger.info(f"成功连接到 Qdrant: {url}")
        except Exception as e:
            logger.error(f"连接 Qdrant 失败: {e}")
            raise

        # 初始化或重建集合
        self._init_collection(recreate_collection)

        # LangChain 向量存储（用于兼容性）
        self.langchain_store = None
        if embeddings:
            self._init_langchain_store()

    def _init_collection(self, recreate: bool = False):
        """初始化 Qdrant 集合"""
        try:
            # 检查集合是否存在
            collections = self.client.get_collections().collections
            collection_names = [c.name for c in collections]

            if self.collection_name in collection_names:
                if recreate:
                    logger.info(f"删除现有集合: {self.collection_name}")
                    self.client.delete_collection(self.collection_name)
                    self._create_collection()
                else:
                    logger.info(f"集合已存在: {self.collection_name}")
                    info = self.client.get_collection(self.collection_name)
                    logger.info(f"集合信息 - 文档数: {info.points_count}, 向量维度: {info.config.params.vectors.size}")
            else:
                self._create_collection()

        except Exception as e:
            logger.error(f"初始化集合失败: {e}")
            raise

    def _create_collection(self):
        """创建新的 Qdrant 集合"""
        try:
            logger.info(f"创建集合: {self.collection_name}")

            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(
                    size=self.vector_size,
                    distance=Distance.COSINE  # 使用余弦相似度
                )
            )

            # 创建索引以提高查询性能
            self._create_indexes()

            logger.info(f"集合 {self.collection_name} 创建成功")

        except Exception as e:
            logger.error(f"创建集合失败: {e}")
            raise

    def ensure_collection(self) -> bool:
        """确保集合存在；Qdrant 重建后可在下一次请求中自动恢复空集合。

        Returns:
            本次是否创建了集合。
        """
        collections = self.client.get_collections().collections
        collection_names = {collection.name for collection in collections}

        if self.collection_name in collection_names:
            return False

        logger.warning(f"集合不存在，正在自动创建: {self.collection_name}")
        self._create_collection()
        return True

    @staticmethod
    def _is_storage_error(error: Exception) -> bool:
        """识别 Qdrant/RocksDB 持久化层返回的不可恢复写入错误。"""
        message = str(error).lower()
        markers = (
            "rocksdb",
            "put_cf",
            "flush_cf",
            "no such file or directory",
            "storage path",
        )
        return any(marker in message for marker in markers)

    def _create_indexes(self):
        """创建字段索引"""
        try:
            # 为常用字段创建索引
            fields_to_index = ['source', 'title', 'file_type']

            for field_name in fields_to_index:
                try:
                    self.client.create_payload_index(
                        collection_name=self.collection_name,
                        field_name=field_name,
                        field_schema="keyword"
                    )
                    logger.info(f"为字段 {field_name} 创建索引成功")
                except Exception as e:
                    # 索引可能已存在，忽略错误
                    logger.debug(f"为字段 {field_name} 创建索引: {e}")

        except Exception as e:
            logger.warning(f"创建索引时出现警告: {e}")

    def _init_langchain_store(self):
        """初始化 LangChain 兼容的向量存储"""
        try:
            self.langchain_store = LangchainQdrant(
                client=self.client,
                collection_name=self.collection_name,
                embeddings=self.embeddings
            )
            logger.info("LangChain 向量存储初始化成功")
        except Exception as e:
            logger.warning(f"LangChain 向量存储初始化失败: {e}")

    def add_documents(
        self,
        documents: List[Dict[str, Any]],
        batch_size: int = 100
    ) -> int:
        """
        添加文档到向量数据库

        Args:
            documents: 文档列表，每个文档包含 content 和 metadata
            batch_size: 批处理大小

        Returns:
            成功添加的文档数量
        """
        if not documents:
            logger.warning("没有文档需要添加")
            return 0

        added_count = 0

        try:
            # 容器或存储卷重建后，长时间运行的 API 无需重启即可恢复。
            self.ensure_collection()

            # 分批处理
            for i in range(0, len(documents), batch_size):
                batch = documents[i:i + batch_size]

                # 准备数据点
                points = []
                for doc in batch:
                    doc_id = doc.get('id', str(uuid.uuid4()))
                    content = doc.get('content', '')

                    if not content:
                        logger.warning(f"文档 {doc_id} 内容为空，跳过")
                        continue

                    # 生成嵌入向量
                    if self.embeddings:
                        embedding = self.embeddings.embed_query(content)
                    else:
                        logger.warning("未提供嵌入模型，无法添加文档")
                        return 0

                    # 准备元数据
                    doc_metadata = doc.get('metadata', {}) or {}
                    # 确保元数据中的值不是复杂对象
                    safe_metadata = {}
                    for key, value in doc_metadata.items():
                        # 只保留简单类型的值
                        if isinstance(value, (str, int, float, bool)):
                            safe_metadata[key] = value
                        elif value is None:
                            # 可以跳过 None 值，或者保留它
                            continue

                    metadata = {
                        'title': str(doc.get('title', '')),
                        'source': str(doc.get('source', 'unknown')),
                        'file_path': str(doc.get('file_path', '')),
                        'file_type': str(doc.get('file_type', '')),
                        'updated_at': doc.get('updated_at', datetime.now().timestamp()),
                        **safe_metadata
                    }

                    # 创建数据点
                    point = PointStruct(
                        id=doc_id,
                        vector=embedding,
                        payload={
                            'content': content,
                            **metadata
                        }
                    )
                    points.append(point)

                # 批量插入
                if points:
                    self.client.upsert(
                        collection_name=self.collection_name,
                        points=points
                    )
                    added_count += len(points)
                    logger.info(f"成功添加 {len(points)} 个文档（总计 {added_count}/{len(documents)}）")

            logger.info(f"文档添加完成，总计 {added_count} 个文档")
            return added_count

        except Exception as e:
            logger.error(f"添加文档失败: {e}")
            if self._is_storage_error(e):
                raise QdrantStorageError(
                    "Qdrant 存储目录不可用或 RocksDB 已损坏。请确认 "
                    "/qdrant/storage 挂载存在，重建 Qdrant 向量索引后再同步；"
                    "无需删除本地原始知识文件。"
                ) from e
            raise

    def search(
        self,
        query: str,
        top_k: int = 5,
        score_threshold: float = 0.0,
        source_filter: Optional[str] = None,
        metadata_filter: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        相似性搜索

        Args:
            query: 查询文本
            top_k: 返回结果数量
            score_threshold: 相似度阈值（0-1）
            source_filter: 数据源过滤
            metadata_filter: 元数据过滤条件

        Returns:
            搜索结果列表
        """
        if not query:
            logger.warning("查询文本为空")
            return []

        try:
            self.ensure_collection()

            # 生成查询向量
            if self.embeddings:
                query_vector = self.embeddings.embed_query(query)
            else:
                logger.error("未提供嵌入模型，无法执行搜索")
                return []

            # 构建过滤条件
            search_filter = None
            if source_filter or metadata_filter:
                conditions = []

                if source_filter:
                    conditions.append(
                        FieldCondition(
                            key="source",
                            match=MatchValue(value=source_filter)
                        )
                    )

                if metadata_filter and isinstance(metadata_filter, dict):
                    for key, value in metadata_filter.items():
                        # 确保值不是字典或 None
                        if value is not None and not isinstance(value, dict):
                            try:
                                conditions.append(
                                    FieldCondition(
                                        key=key,
                                        match=MatchValue(value=value)
                                    )
                                )
                            except Exception as e:
                                logger.warning(f"创建过滤条件失败 [{key}={value}]: {e}")
                                continue

                if conditions:
                    search_filter = Filter(must=conditions)

            # 执行搜索
            search_results = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_vector,
                limit=top_k,
                score_threshold=score_threshold,
                query_filter=search_filter
            )

            # 格式化结果
            formatted_results = []
            for result in search_results:
                formatted_results.append({
                    'id': result.id,
                    'content': result.payload.get('content', ''),
                    'metadata': {
                        k: v for k, v in result.payload.items()
                        if k != 'content'
                    },
                    'score': result.score
                })

            logger.info(f"搜索完成，返回 {len(formatted_results)} 个结果")
            return formatted_results

        except Exception as e:
            logger.error(f"搜索失败: {e}")
            raise

    def delete_documents(self, document_ids: List[str]) -> int:
        """
        删除文档

        Args:
            document_ids: 文档 ID 列表

        Returns:
            删除的文档数量
        """
        if not document_ids:
            logger.warning("没有文档需要删除")
            return 0

        try:
            self.client.delete(
                collection_name=self.collection_name,
                points_selector=document_ids
            )

            logger.info(f"成功删除 {len(document_ids)} 个文档")
            return len(document_ids)

        except Exception as e:
            logger.error(f"删除文档失败: {e}")
            raise

    def list_documents(
        self,
        limit: int = 100,
        source_filter: Optional[str] = None,
        file_type_filter: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """列出知识库文档，供 MVP 的资料管理页面使用。"""
        conditions = []
        if source_filter:
            conditions.append(
                FieldCondition(
                    key="source",
                    match=MatchValue(value=source_filter)
                )
            )
        if file_type_filter:
            conditions.append(
                FieldCondition(
                    key="file_type",
                    match=MatchValue(value=file_type_filter)
                )
            )

        scroll_filter = Filter(must=conditions) if conditions else None

        try:
            self.ensure_collection()

            points, _ = self.client.scroll(
                collection_name=self.collection_name,
                scroll_filter=scroll_filter,
                limit=limit,
                with_payload=True,
                with_vectors=False
            )

            documents = []
            for point in points:
                payload = point.payload or {}
                content = str(payload.get('content', ''))
                documents.append({
                    'id': str(point.id),
                    'title': str(payload.get('title') or '未命名文档'),
                    'source': str(payload.get('source') or 'unknown'),
                    'excerpt': content[:300],
                    'file_path': payload.get('file_path') or None,
                    'file_type': payload.get('file_type') or None,
                    'updated_at': payload.get('updated_at')
                })

            documents.sort(
                key=lambda item: item.get('updated_at') or 0,
                reverse=True
            )
            return documents

        except Exception as e:
            logger.error(f"列出文档失败: {e}")
            raise

    def get_collection_info(self) -> Dict[str, Any]:
        """
        获取集合信息

        Returns:
            集合信息字典
        """
        try:
            self.ensure_collection()

            info = self.client.get_collection(self.collection_name)

            return {
                'name': self.collection_name,
                'document_count': info.points_count,
                'vector_size': info.config.params.vectors.size,
                'distance': info.config.params.vectors.distance.value,
                'status': info.status
            }

        except Exception as e:
            logger.error(f"获取集合信息失败: {e}")
            raise

    def clear_collection(self):
        """清空集合"""
        try:
            self.ensure_collection()

            # 获取所有文档 ID
            all_points, _ = self.client.scroll(
                collection_name=self.collection_name,
                limit=10000,
                with_payload=False
            )

            if all_points:
                point_ids = [point.id for point in all_points]
                self.delete_documents(point_ids)

            logger.info(f"集合 {self.collection_name} 已清空")

        except Exception as e:
            logger.error(f"清空集合失败: {e}")
            raise

    def delete_collection(self):
        """删除集合"""
        try:
            self.client.delete_collection(self.collection_name)
            logger.info(f"集合 {self.collection_name} 已删除")

        except Exception as e:
            logger.error(f"删除集合失败: {e}")
            raise


# 便捷函数
def create_qdrant_store(
    url: str = "http://localhost:6333",
    collection_name: str = "article_assistant",
    embeddings=None,
    **kwargs
) -> QdrantVectorStore:
    """
    创建 Qdrant 向量存储的便捷函数

    Args:
        url: Qdrant 服务地址
        collection_name: 集合名称
        embeddings: 嵌入模型实例
        **kwargs: 其他参数

    Returns:
        QdrantVectorStore 实例
    """
    return QdrantVectorStore(
        url=url,
        collection_name=collection_name,
        embeddings=embeddings,
        **kwargs
    )


if __name__ == "__main__":
    import logging

    # 设置日志
    logging.basicConfig(level=logging.INFO)

    print("=" * 50)
    print("Qdrant 向量数据库测试")
    print("=" * 50)

    try:
        # 测试需要先启动 Qdrant 和提供嵌入模型
        from src.embeddings import BGEM3Embeddings

        # 创建嵌入模型
        print("\n1. 初始化嵌入模型...")
        embeddings = BGEM3Embeddings(use_fp16=False, device="cpu")

        # 创建向量存储
        print("2. 初始化向量存储...")
        vector_store = create_qdrant_store(
            embeddings=embeddings,
            recreate_collection=True
        )

        # 测试添加文档
        print("3. 添加测试文档...")
        test_docs = [
            {
                'id': 'doc1',
                'content': 'Docker 是一个开源的应用容器引擎，让开发者可以打包他们的应用以及依赖包到一个可移植的容器中。',
                'title': 'Docker 简介',
                'source': 'test'
            },
            {
                'id': 'doc2',
                'content': '机器学习是人工智能的一个分支，它通过算法让计算机从数据中学习。',
                'title': '机器学习基础',
                'source': 'test'
            },
            {
                'id': 'doc3',
                'content': 'Python 是一种广泛使用的高级编程语言，以其简洁明了的语法而闻名。',
                'title': 'Python 编程',
                'source': 'test'
            }
        ]

        vector_store.add_documents(test_docs)

        # 测试搜索
        print("4. 测试相似性搜索...")
        results = vector_store.search("什么是容器技术？", top_k=2)

        print(f"\n找到 {len(results)} 个相关文档：")
        for i, result in enumerate(results, 1):
            print(f"{i}. {result['metadata']['title']} (相似度: {result['score']:.4f})")
            print(f"   内容: {result['content'][:50]}...")

        # 获取集合信息
        print("\n5. 集合信息：")
        info = vector_store.get_collection_info()
        print(f"   文档数: {info['document_count']}")
        print(f"   向量维度: {info['vector_size']}")
        print(f"   状态: {info['status']}")

        print("\n" + "=" * 50)
        print("测试完成！")
        print("=" * 50)

    except Exception as e:
        print(f"\n测试失败: {e}")
        import traceback
        traceback.print_exc()

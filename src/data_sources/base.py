"""
数据源基类
定义统一的数据源接口
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class DataSource(ABC):
    """
    数据源抽象基类

    所有数据源适配器都需要继承此类并实现相应方法
    """

    def __init__(self, name: str, config: Dict[str, Any]):
        """
        初始化数据源

        Args:
            name: 数据源名称
            config: 配置字典
        """
        self.name = name
        self.config = config
        self.enabled = config.get('enabled', True)
        self.priority = config.get('priority', 1)
        self.last_sync_time = None

        logger.info(f"初始化数据源: {name} (优先级: {self.priority})")

    @abstractmethod
    def fetch_all(self) -> List[Dict[str, Any]]:
        """
        获取所有文档

        Returns:
            文档列表，每个文档包含标准格式：
            {
                'id': str,                    # 文档唯一ID
                'content': str,               # 文档内容
                'title': str,                 # 文档标题
                'source': str,                # 数据源标识
                'metadata': dict,             # 额外元数据
                'updated_at': timestamp       # 更新时间戳
            }
        """
        pass

    @abstractmethod
    def get_changes(self) -> List[Dict[str, Any]]:
        """
        获取变化的文档

        Returns:
            变化文档列表，格式同 fetch_all，但包含变化类型：
            {
                'type': 'added' | 'modified' | 'deleted',
                ...其他字段
            }
        """
        pass

    def count_documents(self) -> int:
        """
        获取文档总数

        Returns:
            文档数量
        """
        try:
            docs = self.fetch_all()
            return len(docs)
        except Exception as e:
            logger.error(f"获取文档数量失败: {e}")
            return 0

    def is_available(self) -> bool:
        """
        检查数据源是否可用

        Returns:
            是否可用
        """
        return self.enabled

    def validate_document(self, document: Dict[str, Any]) -> bool:
        """
        验证文档格式

        Args:
            document: 文档字典

        Returns:
            是否有效
        """
        required_fields = ['id', 'content', 'title']

        for field in required_fields:
            if field not in document:
                logger.warning(f"文档缺少必需字段: {field}")
                return False

        if not document['content'].strip():
            logger.warning(f"文档内容为空: {document['id']}")
            return False

        return True

    def normalize_document(self, raw_document: Dict[str, Any]) -> Dict[str, Any]:
        """
        将原始文档格式转换为标准格式

        Args:
            raw_document: 原始文档

        Returns:
            标准格式的文档
        """
        # 生成ID（如果没有）
        if 'id' not in raw_document:
            raw_document['id'] = self._generate_document_id(raw_document)

        # 确保有标题
        if 'title' not in raw_document or not raw_document['title']:
            raw_document['title'] = self._extract_title(raw_document)

        # 添加数据源信息
        raw_document['source'] = self.name

        # 添加更新时间（如果没有）
        if 'updated_at' not in raw_document:
            raw_document['updated_at'] = datetime.now().timestamp()

        # 确保有 metadata 字段
        if 'metadata' not in raw_document:
            raw_document['metadata'] = {}

        return raw_document

    def _generate_document_id(self, document: Dict[str, Any]) -> str:
        """
        生成文档ID

        Args:
            document: 文档字典

        Returns:
            文档ID
        """
        import hashlib
        import json

        # 使用内容哈希作为ID
        content = document.get('content', '')
        title = document.get('title', '')

        content_str = f"{title}:{content}"
        return hashlib.md5(content_str.encode()).hexdigest()

    def _extract_title(self, document: Dict[str, Any]) -> str:
        """
        从文档中提取标题

        Args:
            document: 文档字典

        Returns:
            标题
        """
        # 尝试从不同字段获取标题
        for field in ['title', 'name', 'filename', 'subject']:
            if field in document and document[field]:
                return str(document[field])

        # 从内容中提取第一行作为标题
        content = document.get('content', '')
        if content:
            first_line = content.split('\n')[0].strip()
            if first_line:
                return first_line[:100]  # 限制标题长度

        return f"文档 {document.get('id', 'unknown')}"

    def get_sync_status(self) -> Dict[str, Any]:
        """
        获取同步状态

        Returns:
            同步状态信息
        """
        return {
            'name': self.name,
            'enabled': self.enabled,
            'priority': self.priority,
            'last_sync_time': self.last_sync_time,
            'available': self.is_available(),
            'document_count': self.count_documents()
        }


class DataSourceException(Exception):
    """数据源异常"""

    def __init__(self, source_name: str, message: str):
        self.source_name = source_name
        self.message = message
        super().__init__(f"[{source_name}] {message}")


class DataSourceConfigException(DataSourceException):
    """数据源配置异常"""

    def __init__(self, source_name: str, config_key: str):
        super().__init__(
            source_name,
            f"缺少必需的配置项: {config_key}"
        )
        self.config_key = config_key


class DataSourceConnectionException(DataSourceException):
    """数据源连接异常"""

    def __init__(self, source_name: str, original_error: Exception):
        super().__init__(
            source_name,
            f"连接失败: {str(original_error)}"
        )
        self.original_error = original_error
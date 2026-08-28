"""
本地文件数据源适配器（基于 LangChain）
支持从本地文件系统读取多种格式文档

运行方式：
- 模块方式: python -m src.data_sources.local_files
- 直接运行: python src/data_sources/local_files.py
- 导入方式: from src.data_sources.local_files import create_local_file_source
"""
import os
import sys
import logging
from typing import List, Dict, Any
from datetime import datetime
import hashlib

# 🔧 修复直接运行时的导入问题
# 获取项目根目录（向上3级：local_files.py -> data_sources -> src -> 项目根）
file_path = os.path.abspath(__file__)
src_dir = os.path.dirname(os.path.dirname(file_path))  # src 目录
project_root = os.path.dirname(src_dir)  # 项目根目录

if project_root not in sys.path:
    sys.path.insert(0, project_root)

# 处理导入问题
try:
    from src.data_sources.base import DataSource, DataSourceConfigException, DataSourceException
except ImportError as e:
    print(f"❌ 导入失败: {e}")
    print(f"当前工作目录: {os.getcwd()}")
    print(f"项目根目录: {project_root}")
    print(f"Python 路径: {sys.path[:3]}")
    print("\n💡 解决方法:")
    print("1. 在项目根目录下运行: cd /Users/yangqiqi/Desktop/huihui/AIWriting && python -m src.data_sources.local_files")
    print("2. 或者使用: python -c \"import sys; sys.path.insert(0, '.'); from src.data_sources.local_files import ...\"")
    sys.exit(1)

logger = logging.getLogger(__name__)

# LangChain Document Loaders（延迟导入，在类定义时设置）
_LANGCHAIN_LOADERS = None

def _get_langchain_loaders():
    """延迟获取 LangChain Loaders"""
    global _LANGCHAIN_LOADERS
    if _LANGCHAIN_LOADERS is not None:
        return _LANGCHAIN_LOADERS

    try:
        # 新版 LangChain 使用 langchain_community
        from langchain_community.document_loaders import (
            TextLoader,
            PyPDFLoader,
            Docx2txtLoader,
            UnstructuredExcelLoader,
            UnstructuredPowerPointLoader,
            CSVLoader
        )
        _LANGCHAIN_LOADERS = {
            '.txt': TextLoader,
            '.md': TextLoader,
            '.csv': CSVLoader,
            '.pdf': PyPDFLoader,
            '.docx': Docx2txtLoader,
            '.pptx': UnstructuredPowerPointLoader,
            '.xlsx': UnstructuredExcelLoader,
        }
        logger.info("LangChain Loaders 加载成功")
    except ImportError:
        _LANGCHAIN_LOADERS = {}
        logger.warning("LangChain 未安装，请运行: pip install langchain langchain-community pypdf docx2txt")

    return _LANGCHAIN_LOADERS


def is_langchain_available():
    """检查 LangChain 是否可用"""
    return bool(_get_langchain_loaders())


class LocalFileSource(DataSource):
    """
    本地文件数据源（基于 LangChain）

    支持的文件类型：
    - 文本类: .md, .txt, .csv
    - 文档类: .pdf, .docx, .pptx
    - 数据类: .xlsx
    """

    def __init__(self, name: str = "local_files", config: Dict[str, Any] = None):
        """
        初始化本地文件数据源

        Args:
            name: 数据源名称
            config: 配置字典，包含：
                - directory: 文件目录路径
                - supported_extensions: 支持的文件扩展名列表
                - recursive: 是否递归搜索子目录
                - exclude_dirs: 排除的目录列表
        """
        if config is None:
            config = {}

        # 验证必需配置
        if 'directory' not in config:
            raise DataSourceConfigException(name, 'directory')

        super().__init__(name, config)

        # 检查 LangChain 可用性
        if not is_langchain_available():
            logger.warning("LangChain 未安装，文档处理功能受限")

        self.directory = config['directory']
        self.supported_extensions = config.get(
            'supported_extensions',
            ['.md', '.txt', '.pdf', '.docx']
        )
        self.recursive = config.get('recursive', True)
        self.exclude_dirs = set(config.get('exclude_dirs', [
            '__pycache__', '.git', '.idea', 'node_modules', 'venv'
        ]))

        logger.info(f"本地文件数据源初始化完成 - 目录: {self.directory}")

    def fetch_all(self) -> List[Dict[str, Any]]:
        """
        获取所有文档

        Returns:
            文档列表
        """
        documents = []

        if not os.path.exists(self.directory):
            logger.error(f"目录不存在: {self.directory}")
            return documents

        try:
            # 遍历文件
            for root, dirs, files in os.walk(self.directory):
                # 过滤排除的目录
                dirs[:] = [d for d in dirs if d not in self.exclude_dirs]

                for file in files:
                    file_path = os.path.join(root, file)

                    # 检查文件扩展名
                    file_ext = os.path.splitext(file)[1].lower()

                    if file_ext in self.supported_extensions:
                        try:
                            document = self._process_file(file_path)
                            if document:
                                documents.append(document)
                        except Exception as e:
                            logger.warning(f"处理文件失败 {file_path}: {e}")
                            continue

            logger.info(f"从本地文件读取了 {len(documents)} 个文档")
            return documents

        except Exception as e:
            logger.error(f"获取本地文件失败: {e}")
            raise DataSourceException(self.name, f"获取文件失败: {e}")

    def get_changes(self) -> List[Dict[str, Any]]:
        """
        获取变化的文件（简化版：返回所有文件）

        在实际应用中，可以记录上次同步时间，只返回变化的文件

        Returns:
            变化文档列表
        """
        # 简化实现：返回所有文件
        all_documents = self.fetch_all()

        # 标记为新增或修改
        for doc in all_documents:
            if self.last_sync_time is None:
                doc['type'] = 'added'
            elif doc['updated_at'] > self.last_sync_time:
                doc['type'] = 'modified'
            else:
                doc['type'] = 'unchanged'

        return [doc for doc in all_documents if doc['type'] != 'unchanged']

    def _process_file(self, file_path: str) -> Dict[str, Any]:
        """
        使用 LangChain 处理单个文件

        Args:
            file_path: 文件路径

        Returns:
            文档字典
        """
        loaders = _get_langchain_loaders()

        if not loaders:
            raise ImportError("请安装 LangChain: pip install langchain langchain-community pypdf docx2txt")

        # 获取文件信息
        file_ext = os.path.splitext(file_path)[1].lower()
        file_stat = os.stat(file_path)

        # 选择对应的 Loader
        loader_class = loaders.get(file_ext)
        if not loader_class:
            logger.warning(f"不支持的文件类型: {file_ext}")
            return None

        # 读取内容（使用 LangChain）
        try:
            loader = loader_class(file_path)
            docs = loader.load()

            if not docs:
                logger.warning(f"文档为空: {file_path}")
                return None

            # 提取内容（合并所有页）
            content = self._extract_content(docs)

            # 提取标题
            title = self._extract_title(file_path, docs)

            # 创建文档
            document = {
                'id': self._generate_file_id(file_path),
                'content': content,
                'title': title,
                'source': self.name,
                'metadata': {
                    'file_path': file_path,
                    'file_name': os.path.basename(file_path),
                    'file_type': file_ext,
                    'file_size': file_stat.st_size,
                    'pages': len(docs) if file_ext == '.pdf' else 1,
                    'loader': loader_class.__name__,
                    'created_at': file_stat.st_ctime,
                    'modified_at': file_stat.st_mtime
                },
                'updated_at': file_stat.st_mtime
            }

            logger.debug(f"成功处理文件: {file_path} ({len(content)} 字符)")
            return document

        except Exception as e:
            logger.warning(f"读取文件内容失败 {file_path}: {e}")
            return None

    def _extract_content(self, docs: List[Any]) -> str:
        """
        从 LangChain Document 对象中提取内容

        Args:
            docs: LangChain Document 列表

        Returns:
            合并后的文本内容
        """
        contents = [doc.page_content for doc in docs if doc.page_content]
        return '\n\n'.join(filter(None, contents))

    def _extract_title(self, file_path: str, docs: List[Any]) -> str:
        """
        从文档提取标题

        Args:
            file_path: 文件路径
            docs: LangChain Document 列表

        Returns:
            标题
        """
        # 优先从文件名获取
        file_name = os.path.splitext(os.path.basename(file_path))[0]

        # 尝试从文档内容提取
        if docs and docs[0].page_content:
            first_line = docs[0].page_content.split('\n')[0].strip()
            if first_line and len(first_line) < 100:
                return first_line

        return file_name

    def _generate_file_id(self, file_path: str) -> str:
        """
        生成文件ID

        Args:
            file_path: 文件路径

        Returns:
            文件ID
        """
        # 使用文件路径的哈希作为ID
        return hashlib.md5(file_path.encode()).hexdigest()

    def update_sync_time(self):
        """更新最后同步时间"""
        self.last_sync_time = datetime.now().timestamp()
        logger.info(f"更新同步时间: {datetime.fromtimestamp(self.last_sync_time)}")

    @classmethod
    def get_supported_formats(cls) -> List[str]:
        """获取所有支持的格式"""
        return list(_get_langchain_loaders().keys())


# 便捷函数
def create_local_file_source(
    directory: str,
    **kwargs
) -> LocalFileSource:
    """
    创建本地文件数据源的便捷函数

    Args:
        directory: 文件目录路径
        **kwargs: 其他配置参数

    Returns:
        LocalFileSource 实例
    """
    config = {'directory': directory, **kwargs}
    return LocalFileSource(config=config)


if __name__ == "__main__":
    import logging

    # 设置日志
    logging.basicConfig(level=logging.INFO)

    print("=" * 50)
    print("本地文件数据源测试（LangChain 版本）")
    print("=" * 50)

    try:
        # 重新导入（确保使用修复后的路径）
        from src.data_sources.local_files import LocalFileSource, create_local_file_source

        # 检查支持的格式
        print(f"\n支持的格式: {LocalFileSource.get_supported_formats()}")

        # 创建数据源
        source = create_local_file_source(
            directory="./data/local_docs",
            supported_extensions=['.md', '.txt'],
            recursive=False
        )

        # 测试获取所有文档
        print("\n1. 获取文档...")
        documents = source.fetch_all()

        print(f"找到 {len(documents)} 个文档:")
        for i, doc in enumerate(documents[:3], 1):  # 只显示前3个
            print(f"{i}. {doc['title']}")
            print(f"   类型: {doc['metadata']['file_type']}")
            print(f"   长度: {len(doc['content'])} 字符")
            print(f"   Loader: {doc['metadata']['loader']}")
            print(f"   内容预览: {doc['content'][:80]}...")
            print()

        # 获取同步状态
        print("2. 同步状态:")
        status = source.get_sync_status()
        for key, value in status.items():
            print(f"   {key}: {value}")

        print("\n" + "=" * 50)
        print("测试完成！")
        print("=" * 50)

    except Exception as e:
        print(f"\n测试失败: {e}")
        import traceback
        traceback.print_exc()
"""
有道云笔记数据源适配器
支持从导出的有道云笔记中读取内容
"""
import os
import logging
from typing import List, Dict, Any
from datetime import datetime
import hashlib

from .base import DataSource, DataSourceConfigException, DataSourceException

logger = logging.getLogger(__name__)


class YoudaoNoteSource(DataSource):
    """
    有道云笔记数据源

    通过导出的笔记文件读取内容。
    支持的导出格式：
    - .md: Markdown 格式
    - .txt: 纯文本格式
    """

    def __init__(self, name: str = "youdao", config: Dict[str, Any] = None):
        """
        初始化有道云笔记数据源

        Args:
            name: 数据源名称
            config: 配置字典，包含：
                - export_path: 导出文件目录路径
                - file_pattern: 文件匹配模式（可选）
        """
        if config is None:
            config = {}

        # 验证必需配置
        if 'export_path' not in config:
            raise DataSourceConfigException(name, 'export_path')

        super().__init__(name, config)

        self.export_path = config['export_path']
        self.file_pattern = config.get('file_pattern', None)

        # 支持的文件类型
        self.supported_extensions = ['.md', '.txt']

        logger.info(f"有道云笔记数据源初始化完成 - 导出路径: {self.export_path}")

    def fetch_all(self) -> List[Dict[str, Any]]:
        """
        获取所有笔记

        Returns:
            笔记文档列表
        """
        documents = []

        if not os.path.exists(self.export_path):
            logger.error(f"有道云笔记导出路径不存在: {self.export_path}")
            return documents

        try:
            # 遍历导出目录
            for root, dirs, files in os.walk(self.export_path):
                for file in files:
                    file_path = os.path.join(root, file)

                    # 检查文件扩展名
                    file_ext = os.path.splitext(file)[1].lower()

                    if file_ext in self.supported_extensions:
                        # 应用文件模式过滤
                        if self.file_pattern and self.file_pattern not in file:
                            continue

                        try:
                            document = self._process_note(file_path)
                            if document:
                                documents.append(document)
                        except Exception as e:
                            logger.warning(f"处理笔记失败 {file_path}: {e}")
                            continue

            logger.info(f"从有道云笔记读取了 {len(documents)} 个文档")
            return documents

        except Exception as e:
            logger.error(f"获取有道云笔记失败: {e}")
            raise DataSourceException(self.name, f"获取笔记失败: {e}")

    def get_changes(self) -> List[Dict[str, Any]]:
        """
        获取变化的笔记（简化版：返回所有笔记）

        Returns:
            变化文档列表
        """
        # 简化实现：返回所有笔记
        all_documents = self.fetch_all()

        # 标记变化类型
        for doc in all_documents:
            if self.last_sync_time is None:
                doc['type'] = 'added'
            elif doc['updated_at'] > self.last_sync_time:
                doc['type'] = 'modified'
            else:
                doc['type'] = 'unchanged'

        return [doc for doc in all_documents if doc['type'] != 'unchanged']

    def _process_note(self, file_path: str) -> Dict[str, Any]:
        """
        处理单个笔记文件

        Args:
            file_path: 文件路径

        Returns:
            笔记文档字典
        """
        # 获取文件信息
        file_ext = os.path.splitext(file_path)[1].lower()
        file_stat = os.stat(file_path)

        # 读取内容
        try:
            content = self._read_note_content(file_path, file_ext)
        except Exception as e:
            logger.warning(f"读取笔记内容失败 {file_path}: {e}")
            return None

        if not content or not content.strip():
            logger.warning(f"笔记内容为空: {file_path}")
            return None

        # 提取标题和元数据
        title, metadata = self._extract_note_metadata(file_path, content)

        # 创建文档
        document = {
            'id': self._generate_note_id(file_path),
            'content': content,
            'title': title,
            'source': self.name,
            'metadata': {
                'file_path': file_path,
                'file_name': os.path.basename(file_path),
                'file_type': file_ext,
                'notebook': self._extract_notebook_name(file_path),
                'file_size': file_stat.st_size,
                **metadata
            },
            'updated_at': file_stat.st_mtime
        }

        return document

    def _read_note_content(self, file_path: str, file_ext: str) -> str:
        """
        读取笔记内容

        Args:
            file_path: 文件路径
            file_ext: 文件扩展名

        Returns:
            笔记内容
        """
        # 尝试不同的编码
        encodings = ['utf-8', 'gbk', 'gb2312', 'latin-1']

        for encoding in encodings:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    content = f.read()

                # 清理内容
                content = self._clean_note_content(content)
                return content

            except UnicodeDecodeError:
                continue
            except Exception as e:
                logger.warning(f"用编码 {encoding} 读取文件失败: {e}")
                continue

        raise IOError(f"无法用任何编码读取笔记: {file_path}")

    def _clean_note_content(self, content: str) -> str:
        """
        清理笔记内容

        Args:
            content: 原始内容

        Returns:
            清理后的内容
        """
        # 移除多余的空行
        lines = content.split('\n')
        cleaned_lines = []

        prev_empty = False
        for line in lines:
            is_empty = not line.strip()

            # 避免连续多个空行
            if is_empty and prev_empty:
                continue

            cleaned_lines.append(line)
            prev_empty = is_empty

        return '\n'.join(cleaned_lines).strip()

    def _extract_note_metadata(self, file_path: str, content: str) -> tuple:
        """
        提取笔记元数据

        Args:
            file_path: 文件路径
            content: 笔记内容

        Returns:
            (标题, 元数据字典)
        """
        metadata = {}

        # 从文件名提取标题
        file_name = os.path.splitext(os.path.basename(file_path))[0]

        # 尝试从内容提取标题（Markdown 标题或第一行）
        title = self._extract_title_from_content(content)

        if not title or title == file_name:
            title = file_name

        # 提取标签（如果有）
        tags = self._extract_tags(content)
        if tags:
            metadata['tags'] = tags

        # 提取创建日期（如果有）
        created_date = self._extract_created_date(content)
        if created_date:
            metadata['created_date'] = created_date

        return title, metadata

    def _extract_title_from_content(self, content: str) -> str:
        """
        从内容提取标题

        Args:
            content: 笔记内容

        Returns:
            标题
        """
        lines = content.split('\n')

        for line in lines[:10]:  # 只检查前10行
            line = line.strip()

            # Markdown 标题
            if line.startswith('#'):
                title = line.lstrip('#').strip()
                if title:
                    return title

            # 第一行非空内容作为标题
            if line and not line.startswith('#'):
                if len(line) < 100:  # 限制标题长度
                    return line

        return ""

    def _extract_tags(self, content: str) -> List[str]:
        """
        提取标签

        Args:
            content: 笔记内容

        Returns:
            标签列表
        """
        tags = []
        lines = content.split('\n')

        for line in lines:
            line = line.strip()
            # 查找标签格式：#标签 或 标签:
            if line.startswith('#') and not line.startswith('##'):
                tag_line = line.lstrip('#').strip()
                if tag_line and ':' not in tag_line:
                    tags.append(tag_line)
            elif line.startswith('标签:') or line.startswith('Tags:'):
                tag_part = line.split(':', 1)[1].strip()
                tags.extend([tag.strip() for tag in tag_part.split(',') if tag.strip()])

        return tags[:10]  # 限制标签数量

    def _extract_created_date(self, content: str) -> str:
        """
        提取创建日期

        Args:
            content: 笔记内容

        Returns:
            创建日期字符串
        """
        lines = content.split('\n')

        for line in lines[:5]:  # 只检查前5行
            line = line.strip().lower()

            if '创建日期' in line or 'created' in line or 'date' in line:
                # 提取日期部分
                if ':' in line:
                    date_part = line.split(':', 1)[1].strip()
                    if date_part:
                        return date_part

        return ""

    def _extract_notebook_name(self, file_path: str) -> str:
        """
        提取笔记本名称（从目录结构）

        Args:
            file_path: 文件路径

        Returns:
            笔记本名称
        """
        # 获取相对路径
        rel_path = os.path.relpath(file_path, self.export_path)

        # 提取目录名
        if os.path.dirname(rel_path):
            notebook = os.path.basename(os.path.dirname(rel_path))
            return notebook

        return "默认笔记本"

    def _generate_note_id(self, file_path: str) -> str:
        """
        生成笔记ID

        Args:
            file_path: 文件路径

        Returns:
            笔记ID
        """
        # 使用文件路径的哈希作为ID
        return hashlib.md5(file_path.encode()).hexdigest()

    def update_sync_time(self):
        """更新最后同步时间"""
        self.last_sync_time = datetime.now().timestamp()
        logger.info(f"更新同步时间: {datetime.fromtimestamp(self.last_sync_time)}")


# 便捷函数
def create_youdao_note_source(
    export_path: str,
    **kwargs
) -> YoudaoNoteSource:
    """
    创建有道云笔记数据源的便捷函数

    Args:
        export_path: 导出文件目录路径
        **kwargs: 其他配置参数

    Returns:
        YoudaoNoteSource 实例
    """
    config = {'export_path': export_path, **kwargs}
    return YoudaoNoteSource(config=config)


if __name__ == "__main__":
    import logging

    # 设置日志
    logging.basicConfig(level=logging.INFO)

    print("=" * 50)
    print("有道云笔记数据源测试")
    print("=" * 50)

    try:
        # 创建测试数据源
        # 注意：需要先创建测试目录和文件
        test_export_path = "./data/youdao_notes"

        if not os.path.exists(test_export_path):
            print(f"\n创建测试目录: {test_export_path}")
            os.makedirs(test_export_path, exist_ok=True)

            # 创建测试文件
            test_file = os.path.join(test_export_path, "test_note.md")
            with open(test_file, 'w', encoding='utf-8') as f:
                f.write("""# 测试笔记标题

这是一篇测试笔记的内容。

## 第一节

这是第一节的内容。

## 第二节

这是第二节的内容。

标签: 测试, 笔记
创建日期: 2024-01-01
""")

        # 创建数据源
        source = create_youdao_note_source(export_path=test_export_path)

        # 测试获取所有笔记
        print("\n1. 获取笔记...")
        documents = source.fetch_all()

        print(f"找到 {len(documents)} 个笔记:")
        for i, doc in enumerate(documents, 1):
            print(f"{i}. {doc['title']}")
            print(f"   文件类型: {doc['metadata']['file_type']}")
            print(f"   笔记本: {doc['metadata']['notebook']}")
            print(f"   内容长度: {len(doc['content'])} 字符")
            if 'tags' in doc['metadata']:
                print(f"   标签: {', '.join(doc['metadata']['tags'])}")
            print(f"   内容预览: {doc['content'][:50]}...")

        # 获取同步状态
        print("\n2. 同步状态:")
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
"""
数据同步编排器
管理多数据源的同步操作
"""
import asyncio
import logging
import time
from typing import Dict, Any, List, Optional
from datetime import datetime

from ..data_sources import LocalFileSource, YoudaoNoteSource, DataSource

logger = logging.getLogger(__name__)


class DataSyncOrchestrator:
    """
    数据同步编排器

    负责：
    - 管理多个数据源
    - 执行数据同步
    - 错误处理和重试
    - 进度跟踪
    """

    def __init__(
        self,
        vector_store,
        data_sources_config: Dict[str, Any]
    ):
        """
        初始化数据同步编排器

        Args:
            vector_store: 向量数据库实例
            data_sources_config: 数据源配置字典
        """
        self.vector_store = vector_store
        self.data_sources_config = data_sources_config
        self.data_sources: Dict[str, DataSource] = {}
        self.sync_stats = {}

        # 初始化数据源
        self._init_data_sources()

        logger.info(f"数据同步编排器初始化完成，管理 {len(self.data_sources)} 个数据源")

    def _init_data_sources(self):
        """初始化数据源"""
        # 初始化本地文件数据源
        local_config = self.data_sources_config.get('local_files', {})
        if local_config.get('enabled', False):
            try:
                self.data_sources['local_files'] = LocalFileSource(
                    name='local_files',
                    config=local_config
                )
                logger.info("本地文件数据源初始化成功")
            except Exception as e:
                logger.warning(f"本地文件数据源初始化失败: {e}")

        # 初始化有道云笔记数据源
        youdao_config = self.data_sources_config.get('youdao', {})
        if youdao_config.get('enabled', False):
            try:
                self.data_sources['youdao'] = YoudaoNoteSource(
                    name='youdao',
                    config=youdao_config
                )
                logger.info("有道云笔记数据源初始化成功")
            except Exception as e:
                logger.warning(f"有道云笔记数据源初始化失败: {e}")

        # 可以添加更多数据源...
        # dify_config = self.data_sources_config.get('dify', {})
        # if dify_config.get('enabled', False):
        #     from ..data_sources import DifySource
        #     self.data_sources['dify'] = DifySource(config=dify_config)

    async def sync(
        self,
        source: Optional[str] = None,
        batch_size: int = 100,
        max_retries: int = 3
    ) -> Dict[str, Any]:
        """
        执行数据同步

        Args:
            source: 指定数据源，None 表示同步所有
            batch_size: 批处理大小
            max_retries: 最大重试次数

        Returns:
            同步结果
        """
        start_time = time.time()
        total_docs = 0
        total_errors = 0
        results = {}

        # 确定要同步的数据源
        if source:
            sources_to_sync = {source: self.data_sources.get(source)}
            if not sources_to_sync[source]:
                raise ValueError(f"数据源不存在: {source}")
        else:
            sources_to_sync = self.data_sources

        logger.info(f"开始同步 {len(sources_to_sync)} 个数据源")

        # 同步每个数据源
        for source_name, data_source in sources_to_sync.items():
            if not data_source or not data_source.is_available():
                logger.warning(f"数据源 {source_name} 不可用，跳过")
                results[source_name] = {
                    'success': False,
                    'error': '数据源不可用',
                    'documents_synced': 0
                }
                continue

            try:
                source_result = await self._sync_single_source(
                    data_source=data_source,
                    batch_size=batch_size,
                    max_retries=max_retries
                )

                results[source_name] = source_result
                total_docs += source_result['documents_synced']
                total_errors += source_result['errors']

                logger.info(
                    f"{source_name} 同步完成: "
                    f"{source_result['documents_synced']} 个文档, "
                    f"{source_result['errors']} 个错误"
                )

            except Exception as e:
                logger.error(f"同步 {source_name} 失败: {e}")
                results[source_name] = {
                    'success': False,
                    'error': str(e),
                    'documents_synced': 0,
                    'errors': 1
                }
                total_errors += 1

        # 计算总体统计
        duration = time.time() - start_time
        overall_success = total_errors == 0

        result_summary = {
            'success': overall_success,
            'total_documents': total_docs,
            'total_errors': total_errors,
            'duration': duration,
            'sources_synced': len(sources_to_sync),
            'details': results,
            'timestamp': datetime.now().isoformat()
        }

        logger.info(
            f"数据同步完成: {total_docs} 个文档, "
            f"{total_errors} 个错误, "
            f"耗时 {duration:.2f} 秒"
        )

        return result_summary

    async def _sync_single_source(
        self,
        data_source: DataSource,
        batch_size: int,
        max_retries: int
    ) -> Dict[str, Any]:
        """
        同步单个数据源

        Args:
            data_source: 数据源实例
            batch_size: 批处理大小
            max_retries: 最大重试次数

        Returns:
            同步结果
        """
        retry_count = 0
        documents_synced = 0
        errors = 0

        while retry_count <= max_retries:
            try:
                # 获取文档
                documents = data_source.fetch_all()

                if not documents:
                    return {
                        'success': True,
                        'documents_synced': 0,
                        'errors': 0,
                        'message': '没有文档需要同步'
                    }

                # 分批添加到向量数据库
                for i in range(0, len(documents), batch_size):
                    batch = documents[i:i + batch_size]

                    try:
                        added = self.vector_store.add_documents(batch, batch_size=1)
                        documents_synced += added
                    except Exception as e:
                        logger.warning(f"批次 {i//batch_size + 1} 添加失败: {e}")
                        errors += 1
                        continue

                # 更新同步时间
                data_source.update_sync_time()

                return {
                    'success': True,
                    'documents_synced': documents_synced,
                    'errors': errors,
                    'message': f'成功同步 {documents_synced} 个文档'
                }

            except Exception as e:
                retry_count += 1
                if retry_count <= max_retries:
                    logger.warning(
                        f"同步失败，第 {retry_count} 次重试: {e}"
                    )
                    # 指数退避
                    await asyncio.sleep(2 ** retry_count)
                else:
                    logger.error(f"同步失败，已达到最大重试次数: {e}")
                    return {
                        'success': False,
                        'documents_synced': documents_synced,
                        'errors': errors + 1,
                        'error': str(e)
                    }

        return {
            'success': False,
            'documents_synced': documents_synced,
            'errors': errors,
            'error': '未知错误'
        }

    def get_available_sources(self) -> List[str]:
        """
        获取可用的数据源列表

        Returns:
            数据源名称列表
        """
        return [
            name for name, source in self.data_sources.items()
            if source and source.is_available()
        ]

    def get_source_status(self, source_name: str) -> Optional[Dict[str, Any]]:
        """
        获取数据源状态

        Args:
            source_name: 数据源名称

        Returns:
            数据源状态信息
        """
        source = self.data_sources.get(source_name)
        if source:
            return source.get_sync_status()
        return None

    def get_all_sources_status(self) -> Dict[str, Dict[str, Any]]:
        """
        获取所有数据源状态

        Returns:
            所有数据源的状态信息
        """
        status = {}
        for name, source in self.data_sources.items():
            if source:
                status[name] = source.get_sync_status()
        return status

    async def incremental_sync(self, source: Optional[str] = None) -> Dict[str, Any]:
        """
        增量同步（只同步变化的文档）

        Args:
            source: 指定数据源，None 表示同步所有

        Returns:
            同步结果
        """
        # 这里可以实现更精细的增量同步逻辑
        # 目前简化为调用常规同步
        logger.info("执行增量同步...")
        return await self.sync(source)


# 辅助函数
async def sync_all_data(vector_store, config: Dict[str, Any]) -> Dict[str, Any]:
    """
    同步所有数据的便捷函数

    Args:
        vector_store: 向量数据库实例
        config: 数据源配置

    Returns:
        同步结果
    """
    orchestrator = DataSyncOrchestrator(
        vector_store=vector_store,
        data_sources_config=config
    )
    return await orchestrator.sync()


if __name__ == "__main__":
    import asyncio
    import logging

    # 设置日志
    logging.basicConfig(level=logging.INFO)

    async def test_sync():
        print("=" * 50)
        print("数据同步测试")
        print("=" * 50)

        try:
            # 这里需要实际的向量存储实例
            print("\n数据同步测试需要:")
            print("1. 向量存储实例")
            print("2. 配置的数据源")
            print("3. 相关数据文件")

            print("\n请确保以上条件满足后运行完整测试")

            # 测试配置创建
            test_config = {
                'youdao': {
                    'enabled': False,
                    'export_path': './data/youdao_notes'
                },
                'local_files': {
                    'enabled': True,
                    'directory': './data/local_docs',
                    'supported_extensions': ['.md', '.txt'],
                    'recursive': False
                }
            }

            print("\n测试配置:")
            print(f"  有道云笔记: {'启用' if test_config['youdao']['enabled'] else '禁用'}")
            print(f"  本地文件: {'启用' if test_config['local_files']['enabled'] else '禁用'}")

        except Exception as e:
            print(f"\n测试失败: {e}")
            import traceback
            traceback.print_exc()

    # 运行测试
    asyncio.run(test_sync())
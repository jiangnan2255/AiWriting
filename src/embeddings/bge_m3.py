"""
BGE-M3 嵌入模型封装
基于 FlagEmbedding 库实现，支持 LangChain 接口
"""
from typing import List
import logging
import torch

try:
    from FlagEmbedding import BGEM3FlagModel
except ImportError:
    raise ImportError(
        "请安装 FlagEmbedding: pip install FlagEmbedding"
    )

try:
    # LangChain 1.x 使用 langchain_core
    from langchain_core.embeddings import Embeddings
except ImportError:
    raise ImportError(
        "请安装 langchain: pip install langchain"
    )

logger = logging.getLogger(__name__)


class BGEM3Embeddings(Embeddings):
    """
    BGE-M3 嵌入模型的 LangChain 兼容包装器

    特性：
    - 支持多语言（中文、英文等）
    - 支持长文本（最长 8192 token）
    - 支持 CPU/GPU 运行
    - 支持 FP16 精度以节省内存
    """

    def __init__(
        self,
        model_name: str = 'BAAI/bge-m3',
        use_fp16: bool = True,
        device: str = "auto",
        batch_size: int = 32,
        max_length: int = 512
    ):
        """
        初始化 BGE-M3 嵌入模型

        Args:
            model_name: 模型名称，默认为 'BAAI/bge-m3'
            use_fp16: 是否使用 FP16 精度，默认为 True
            device: 运行设备，'auto' 自动选择，'cpu' 或 'cuda'
            batch_size: 批处理大小，默认为 32
            max_length: 最大文本长度，默认为 512
        """
        logger.info(f"加载 BGE-M3 模型: {model_name}")

        # 设备选择
        if device == "auto":
            self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        else:
            self.device = device

        logger.info(f"使用设备: {self.device}")

        # 初始化模型
        try:
            self.model = BGEM3FlagModel(
                model_name,
                use_fp16=use_fp16 and self.device == 'cuda'
            )
            logger.info("BGE-M3 模型加载成功")
        except Exception as e:
            logger.error(f"BGE-M3 模型加载失败: {e}")
            raise

        # 模型参数
        self.batch_size = batch_size
        self.max_length = max_length
        self.dimension = 1024  # BGE-M3 的输出维度

        logger.info(f"模型配置 - batch_size: {batch_size}, max_length: {max_length}")

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """
        生成文档嵌入向量

        Args:
            texts: 文本列表

        Returns:
            嵌入向量列表，每个向量是 1024 维的浮点数列表
        """
        if not texts:
            return []

        try:
            # 使用 BGE-M3 生成嵌入
            embeddings = self.model.encode(
                texts,
                batch_size=self.batch_size,
                max_length=self.max_length,
                return_dense=True,  # 只返回稠密向量
                return_sparse=False,  # 不返回稀疏向量
                return_colbert_vecs=False
            )['dense_vecs']

            # 转换为 Python 列表格式
            return embeddings.tolist()

        except Exception as e:
            logger.error(f"生成文档嵌入失败: {e}")
            raise

    def embed_query(self, text: str) -> List[float]:
        """
        生成查询嵌入向量

        Args:
            text: 查询文本

        Returns:
            1024 维的嵌入向量
        """
        try:
            # 单个查询文本
            embeddings = self.model.encode(
                [text],
                return_dense=True
            )['dense_vecs']

            return embeddings[0].tolist()

        except Exception as e:
            logger.error(f"生成查询嵌入失败: {e}")
            raise

    async def aembed_documents(self, texts: List[str]) -> List[List[float]]:
        """
        异步生成文档嵌入向量

        Args:
            texts: 文本列表

        Returns:
            嵌入向量列表
        """
        # BGE-M3 目前不支持异步，使用同步方法包装
        return self.embed_documents(texts)

    async def aembed_query(self, text: str) -> List[float]:
        """
        异步生成查询嵌入向量

        Args:
            text: 查询文本

        Returns:
            嵌入向量
        """
        # BGE-M3 目前不支持异步，使用同步方法包装
        return self.embed_query(text)

    def __call__(self, text: str) -> List[float]:
        """
        使对象可调用，方便直接使用

        Args:
            text: 输入文本

        Returns:
            嵌入向量
        """
        return self.embed_query(text)


# 便捷函数
def create_bge_m3_embeddings(
    model_name: str = 'BAAI/bge-m3',
    use_fp16: bool = True,
    device: str = "auto",
    **kwargs
) -> BGEM3Embeddings:
    """
    创建 BGE-M3 嵌入模型的便捷函数

    Args:
        model_name: 模型名称
        use_fp16: 是否使用 FP16
        device: 运行设备
        **kwargs: 其他参数

    Returns:
        BGEM3Embeddings 实例
    """
    return BGEM3Embeddings(
        model_name=model_name,
        use_fp16=use_fp16,
        device=device,
        **kwargs
    )


if __name__ == "__main__":
    # 测试代码
    import logging

    # 设置日志
    logging.basicConfig(level=logging.INFO)

    print("=" * 50)
    print("BGE-M3 嵌入模型测试")
    print("=" * 50)

    try:
        # 创建嵌入模型
        embeddings = create_bge_m3_embeddings(
            use_fp16=False,  # 测试时使用 FP32
            device="cpu"
        )

        # 测试文档嵌入
        test_docs = [
            "Docker 是一个开源的应用容器引擎，让开发者可以打包他们的应用以及依赖包到一个可移植的容器中。",
            "机器学习是人工智能的一个分支，它通过算法让计算机从数据中学习。",
            "Python 是一种广泛使用的高级编程语言，以其简洁明了的语法而闻名。"
        ]

        print("\n生成文档嵌入...")
        doc_embeddings = embeddings.embed_documents(test_docs)
        print(f"成功生成 {len(doc_embeddings)} 个文档嵌入")
        print(f"每个嵌入的维度: {len(doc_embeddings[0])}")

        # 测试查询嵌入
        test_query = "什么是容器技术？"
        print(f"\n生成查询嵌入: '{test_query}'")
        query_embedding = embeddings.embed_query(test_query)
        print(f"查询嵌入维度: {len(query_embedding)}")

        # 计算相似度
        import numpy as np

        query_np = np.array(query_embedding)
        similarities = []

        for i, doc_emb in enumerate(doc_embeddings):
            doc_np = np.array(doc_emb)
            # 余弦相似度
            similarity = np.dot(query_np, doc_np) / (
                np.linalg.norm(query_np) * np.linalg.norm(doc_np)
            )
            similarities.append((i, similarity))
            print(f"文档 {i+1} 相似度: {similarity:.4f}")

        # 找到最相似的文档
        similarities.sort(key=lambda x: x[1], reverse=True)
        best_match_idx, best_similarity = similarities[0]
        print(f"\n最匹配的文档是第 {best_match_idx+1} 个，相似度: {best_similarity:.4f}")
        print(f"内容: {test_docs[best_match_idx]}")

        print("\n" + "=" * 50)
        print("测试完成！")
        print("=" * 50)

    except Exception as e:
        print(f"\n测试失败: {e}")
        import traceback
        traceback.print_exc()




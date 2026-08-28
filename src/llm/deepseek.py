"""
DeepSeek API 集成
提供基于 DeepSeek API 的大语言模型服务
"""
import os
import logging
from typing import Optional, List, Dict, Any

try:
    from langchain_openai import ChatOpenAI
    # LangChain 1.x 使用 langchain_core.messages
    from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
except ImportError:
    raise ImportError(
        "请安装 langchain-openai: pip install langchain-openai"
    )

try:
    from dotenv import load_dotenv
except ImportError:
    raise ImportError(
        "请安装 python-dotenv: pip install python-dotenv"
    )

logger = logging.getLogger(__name__)


class DeepSeekLLM:
    """
    DeepSeek API 的 LangChain 封装

    提供文章写作相关的核心功能：
    - 大纲生成
    - 内容扩写
    - 文档润色
    - 交互式优化
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: str = "https://api.deepseek.com/v1",
        model: str = "deepseek-chat",
        temperature: float = 0.7,
        max_tokens: int = 2000,
        timeout: int = 60
    ):
        """
        初始化 DeepSeek LLM

        Args:
            api_key: DeepSeek API 密钥，如果为 None 则从环境变量读取
            base_url: API 基础 URL
            model: 模型名称
            temperature: 温度参数，控制随机性
            max_tokens: 最大生成 token 数
            timeout: 请求超时时间（秒）
        """
        # 加载环境变量
        load_dotenv()

        # 获取 API 密钥
        if api_key is None:
            api_key = os.getenv('DEEPSEEK_API_KEY')

        if not api_key:
            raise ValueError(
                "请设置 DEEPSEEK_API_KEY 环境变量或直接传入 api_key 参数"
            )

        # 初始化 LangChain ChatOpenAI
        self.llm = ChatOpenAI(
            base_url=base_url,
            api_key=api_key,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
            request_timeout=timeout
        )

        self.model = model
        self.temperature = temperature

        logger.info(f"DeepSeek LLM 初始化完成 - 模型: {model}")

    async def generate_outline(
        self,
        topic: str,
        context: str = "",
        doc_type: str = "blog",
        max_sections: int = 10
    ) -> str:
        """
        生成文章大纲

        Args:
            topic: 文章主题
            context: 相关知识背景
            doc_type: 文档类型
            max_sections: 最大章节数

        Returns:
            文章大纲
        """
        system_prompt = self._get_outline_system_prompt(doc_type)

        human_prompt = f"""文章主题：{topic}

文档类型：{doc_type}

相关知识背景：
{context if context else "暂无相关背景知识"}

请为这个主题创建一个详细的文章大纲（最多{max_sections}个主要章节）。

要求：
1. 大纲应该包含主要章节和子章节
2. 每个章节应该有明确的主题
3. 逻辑清晰，层次分明
4. 考虑目标读者的阅读体验
5. 适合{doc_type}类型的文章结构

请直接输出大纲，不要有额外的解释文字。"""

        try:
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=human_prompt)
            ]

            response = await self.llm.ainvoke(messages)
            logger.info(f"成功生成主题 '{topic}' 的大纲")
            return response.content

        except Exception as e:
            logger.error(f"生成大纲失败: {e}")
            raise

    async def expand_content(
        self,
        section: str,
        context: str = "",
        previous_content: str = "",
        doc_type: str = "blog"
    ) -> str:
        """
        扩写章节内容

        Args:
            section: 章节标题
            context: 相关知识背景
            previous_content: 前文内容（保持连贯性）
            doc_type: 文档类型

        Returns:
            扩写的章节内容
        """
        system_prompt = self._get_expand_system_prompt(doc_type)

        context_section = f"""
相关知识背景：
{context if context else "暂无相关背景知识"}

前文内容：
{previous_content if previous_content else "这是文章的第一个章节"}
""" if context or previous_content else ""

        human_prompt = f"""章节标题：{section}

{context_section}

请扩写这个章节的内容。

要求：
1. 内容详实，有深度
2. 逻辑清晰，段落过渡自然
3. 使用适当的例子和数据支撑
4. 语言流畅，易于理解
5. 与前文内容保持连贯性
6. 适合{doc_type}类型的文章风格

请直接输出章节内容，不要重复章节标题。"""

        try:
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=human_prompt)
            ]

            response = await self.llm.ainvoke(messages)
            logger.info(f"成功扩写章节: {section}")
            return response.content

        except Exception as e:
            logger.error(f"扩写内容失败: {e}")
            raise

    async def refine_content(
        self,
        content: str,
        feedback: str,
        context: str = ""
    ) -> str:
        """
        根据用户反馈优化内容

        Args:
            content: 原内容
            feedback: 用户反馈
            context: 相关背景

        Returns:
            优化后的内容
        """
        system_prompt = """你是一个专业的编辑，擅长根据用户反馈优化文章内容。

你的任务是：
1. 仔细理解用户的反馈意见
2. 保持原文的核心意思和准确性
3. 根据反馈进行相应的修改和优化
4. 改善语言表达和流畅度
5. 调整结构和逻辑
6. 增强文章的可读性和吸引力

重要：
- 不要过度修改，保持原意
- 专注于解决用户提出的问题
- 保持文章的整体风格一致"""

        context_section = f"\n相关背景：\n{context}" if context else ""

        human_prompt = f"""原内容：
{content}

用户反馈：
{feedback}
{context_section}

请根据用户反馈优化这段内容。直接输出优化后的内容，不要有额外的解释。"""

        try:
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=human_prompt)
            ]

            response = await self.llm.ainvoke(messages)
            logger.info("成功优化内容")
            return response.content

        except Exception as e:
            logger.error(f"优化内容失败: {e}")
            raise

    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> str:
        """
        通用聊天补全接口

        Args:
            messages: 消息列表，每条消息包含 role 和 content
            temperature: 温度参数
            max_tokens: 最大 token 数

        Returns:
            模型响应
        """
        try:
            # 转换消息格式
            langchain_messages = []
            for msg in messages:
                role = msg['role']
                content = msg['content']

                if role == 'system':
                    langchain_messages.append(SystemMessage(content=content))
                elif role == 'user':
                    langchain_messages.append(HumanMessage(content=content))
                elif role == 'assistant':
                    langchain_messages.append(AIMessage(content=content))

            # 调用 LLM
            response = await self.llm.ainvoke(langchain_messages)
            return response.content

        except Exception as e:
            logger.error(f"聊天补全失败: {e}")
            raise

    def _get_outline_system_prompt(self, doc_type: str) -> str:
        """获取大纲生成的系统提示词"""
        base_prompt = """你是一个专业的内容策划师，擅长创建清晰、逻辑性强的文章大纲。

你的职责是根据用户需求和相关背景，创建结构化的文章大纲。"""

        doc_type_prompts = {
            "blog": "博客文章应该吸引读者，有清晰的观点和有趣的例子。",
            "tutorial": "教程文章应该循序渐进，步骤清晰，适合初学者。",
            "technical": "技术文章应该准确详细，包含必要的代码和技术细节。",
            "article": "普通文章应该平衡深度和可读性，逻辑严密。"
        }

        specific_prompt = doc_type_prompts.get(doc_type, "")
        return f"{base_prompt}\n\n对于{doc_type}类型：{specific_prompt}"

    def _get_expand_system_prompt(self, doc_type: str) -> str:
        """获取内容扩写的系统提示词"""
        base_prompt = """你是一个专业的内容创作者，擅长根据大纲扩写文章内容。

你的职责是根据章节标题和相关背景，创作高质量的文章内容。"""

        doc_type_prompts = {
            "blog": "博客内容应该生动有趣，有个人观点，吸引读者继续阅读。",
            "tutorial": "教程内容应该详细易懂，包含预期结果和常见问题解答。",
            "technical": "技术内容应该准确专业，包含代码示例和最佳实践。",
            "article": "文章内容应该平衡深度和流畅度，有理有据。"
        }

        specific_prompt = doc_type_prompts.get(doc_type, "")
        return f"{base_prompt}\n\n对于{doc_type}类型：{specific_prompt}"


# 便捷函数
def create_deepseek_llm(**kwargs) -> DeepSeekLLM:
    """
    创建 DeepSeek LLM 的便捷函数

    Args:
        **kwargs: DeepSeekLLM 的初始化参数

    Returns:
        DeepSeekLLM 实例
    """
    return DeepSeekLLM(**kwargs)


if __name__ == "__main__":
    import asyncio
    import logging

    # 设置日志
    logging.basicConfig(level=logging.INFO)

    async def test_deepseek():
        print("=" * 50)
        print("DeepSeek LLM 测试")
        print("=" * 50)

        try:
            # 创建 LLM 实例（需要设置环境变量 DEEPSEEK_API_KEY）
            llm = create_deepseek_llm()

            # 测试大纲生成
            print("\n1. 测试大纲生成...")
            outline = await llm.generate_outline(
                topic="Docker 容器技术入门",
                doc_type="tutorial"
            )
            print("生成的大纲：")
            print(outline)

            # 测试内容扩写
            print("\n2. 测试内容扩写...")
            first_section = "Docker 简介"  # 从大纲中提取的第一个章节
            content = await llm.expand_content(
                section=first_section,
                context="Docker 是一个开源的应用容器引擎",
                doc_type="tutorial"
            )
            print(f"扩写的 '{first_section}' 内容：")
            print(content[:200] + "..." if len(content) > 200 else content)

            # 测试内容优化
            print("\n3. 测试内容优化...")
            refined = await llm.refine_content(
                content=content[:100],
                feedback="请增加一些具体的例子"
            )
            print("优化后的内容：")
            print(refined[:200] + "..." if len(refined) > 200 else refined)

            print("\n" + "=" * 50)
            print("测试完成！")
            print("=" * 50)

        except Exception as e:
            print(f"\n测试失败: {e}")
            import traceback
            traceback.print_exc()

    # 运行测试
    asyncio.run(test_deepseek())
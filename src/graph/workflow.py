"""
文章写作 LangGraph 工作流
编排整个文章写作过程
"""
import logging
from typing import Dict, Any, List
import re

from .state import (
    ArticleWritingState,
    create_initial_state,
    update_progress,
    add_system_message,
    add_error_message,
    get_state_summary,
    WritingStage
)

logger = logging.getLogger(__name__)


class ArticleWritingWorkflow:
    """
    文章写作工作流

    使用 LangGraph 编排完整的文章写作流程：
    1. 知识检索
    2. 大纲生成
    3. 内容扩写
    4. 用户审核
    5. 内容优化
    6. 最终生成
    """

    def __init__(
        self,
        vector_store,
        llm,
        config: Dict[str, Any] = None
    ):
        """
        初始化文章写作工作流

        Args:
            vector_store: 向量数据库实例
            llm: 大语言模型实例
            config: 配置字典
        """
        self.vector_store = vector_store
        self.llm = llm
        self.config = config or {}

        # 工作流配置
        self.max_refinement_iterations = self.config.get(
            'max_refinement_iterations', 3
        )
        self.max_outline_sections = self.config.get(
            'max_outline_sections', 10
        )
        self.knowledge_search_top_k = self.config.get(
            'knowledge_search_top_k', 5
        )

        logger.info("文章写作工作流初始化完成")

    def create_graph(self):
        """
        创建 LangGraph 工作流图

        Returns:
            编译后的工作流图
        """
        try:
            from langgraph.graph import StateGraph, END

            # 创建状态图
            workflow = StateGraph(ArticleWritingState)

            # 添加节点
            workflow.add_node("init", self._init_node)
            workflow.add_node("knowledge_retrieval", self._knowledge_retrieval_node)
            workflow.add_node("outline_generation", self._outline_generation_node)
            workflow.add_node("content_expansion", self._content_expansion_node)
            workflow.add_node("user_review", self._user_review_node)
            workflow.add_node("content_refinement", self._content_refinement_node)
            workflow.add_node("finalization", self._finalization_node)

            # 设置入口
            workflow.set_entry_point("init")

            # 设置边和条件边
            workflow.add_edge("init", "knowledge_retrieval")
            workflow.add_edge("knowledge_retrieval", "outline_generation")
            workflow.add_edge("outline_generation", "content_expansion")
            workflow.add_edge("content_expansion", "user_review")

            # 条件边：根据用户反馈决定下一步
            workflow.add_conditional_edges(
                "user_review",
                self._should_refine_or_finalize,
                {
                    "refine": "content_refinement",
                    "finalize": "finalization"
                }
            )

            # 优化后重新审核
            workflow.add_edge("content_refinement", "user_review")

            # 结束
            workflow.add_edge("finalization", END)

            # 编译工作流
            compiled_workflow = workflow.compile()

            logger.info("LangGraph 工作流创建成功")
            return compiled_workflow

        except ImportError:
            logger.error("请安装 langgraph: pip install langgraph")
            raise
        except Exception as e:
            logger.error(f"创建工作流失败: {e}")
            raise

    def _init_node(self, state: ArticleWritingState) -> ArticleWritingState:
        """
        初始化节点

        Args:
            state: 当前状态

        Returns:
            更新后的状态
        """
        logger.info(f"开始写作流程，主题: {state['topic']}")

        # 更新状态
        update_progress(
            state,
            WritingStage.INIT.value,
            0.05
        )

        add_system_message(
            state,
            f"开始为 '{state['topic']}' 生成 {state['doc_type']} 类型的文章"
        )

        return state

    def _knowledge_retrieval_node(self, state: ArticleWritingState) -> ArticleWritingState:
        """
        知识检索节点

        Args:
            state: 当前状态

        Returns:
            更新后的状态
        """
        logger.info("执行知识检索...")

        try:
            if not state.get('use_knowledge', True):
                state['knowledge_results'] = []
                state['retrieval_summary'] = "用户已关闭本地知识库检索"
                add_system_message(state, "已跳过本地知识库检索")
                update_progress(
                    state,
                    WritingStage.KNOWLEDGE_RETRIEVAL.value,
                    0.15
                )
                return state

            # 构建查询
            query = f"{state['topic']} {state['user_requirements']}"

            # 执行向量搜索
            results = self.vector_store.search(
                query=query,
                top_k=self.knowledge_search_top_k
            )

            state['knowledge_results'] = results

            # 生成可供写作模型直接引用的知识上下文
            if results:
                summary_parts = []
                for i, result in enumerate(results, 1):
                    title = result.get('metadata', {}).get('title', '未知')
                    score = result.get('score', 0.0)
                    content_preview = result.get('content', '')[:1200]

                    summary_parts.append(
                        f"[来源 {i}: {title}，相关度 {score:.2f}]\n{content_preview}"
                    )

                state['retrieval_summary'] = "\n".join(summary_parts)
                add_system_message(
                    state,
                    f"检索到 {len(results)} 个相关知识文档"
                )
            else:
                state['retrieval_summary'] = "未检索到相关知识"
                add_system_message(
                    state,
                    "未检索到相关知识，将基于通用知识生成内容"
                )

            # 更新进度
            update_progress(
                state,
                WritingStage.KNOWLEDGE_RETRIEVAL.value,
                0.15
            )

            logger.info(f"知识检索完成，找到 {len(results)} 个相关文档")
            return state

        except Exception as e:
            logger.error(f"知识检索失败: {e}")
            add_error_message(state, f"知识检索失败: {e}")
            return state

    async def _outline_generation_node(self, state: ArticleWritingState) -> ArticleWritingState:
        """
        大纲生成节点

        Args:
            state: 当前状态

        Returns:
            更新后的状态
        """
        logger.info("生成文章大纲...")

        try:
            # 生成大纲
            outline = await self.llm.generate_outline(
                topic=state['topic'],
                context=state['retrieval_summary'],
                doc_type=state['doc_type'],
                max_sections=self.max_outline_sections
            )

            state['outline'] = outline

            # 解析大纲章节
            state['outline_sections'] = self._parse_outline_sections(outline)

            add_system_message(
                state,
                f"大纲生成完成，包含 {len(state['outline_sections'])} 个章节"
            )

            # 更新进度
            update_progress(
                state,
                WritingStage.OUTLINE_GENERATION.value,
                0.30
            )

            logger.info(f"大纲生成完成，{len(state['outline_sections'])} 个章节")
            return state

        except Exception as e:
            logger.error(f"大纲生成失败: {e}")
            add_error_message(state, f"大纲生成失败: {e}")
            return state

    async def _content_expansion_node(self, state: ArticleWritingState) -> ArticleWritingState:
        """
        内容扩写节点

        Args:
            state: 当前状态

        Returns:
            更新后的状态
        """
        logger.info("扩写文章内容...")

        try:
            if not state['outline_sections']:
                add_error_message(state, "没有可扩写的章节")
                return state

            full_content = ""
            state['section_contents'] = {}

            # 逐个扩写章节
            total_sections = len(state['outline_sections'])
            section_progress = 0.5 / total_sections  # 为每个章节分配进度

            for i, section in enumerate(state['outline_sections']):
                logger.info(f"扩写章节 {i+1}/{total_sections}: {section}")

                try:
                    # 获取前文内容（保持连贯性）
                    previous_content = "\n".join(
                        state['section_contents'].values()
                    )

                    # 扩写章节内容
                    section_content = await self.llm.expand_content(
                        section=section,
                        context=state['retrieval_summary'],
                        previous_content=previous_content,
                        doc_type=state['doc_type']
                    )

                    # 保存章节内容
                    state['section_contents'][section] = section_content

                    # 添加到完整内容
                    full_content += f"\n\n## {section}\n\n{section_content}"

                    # 更新当前章节
                    state['current_section'] = section
                    state['current_section_index'] = i

                    # 更新进度
                    current_progress = 0.3 + ((i + 1) * section_progress)
                    update_progress(
                        state,
                        WritingStage.CONTENT_EXPANSION.value,
                        current_progress
                    )

                    add_system_message(
                        state,
                        f"完成章节 '{section}' ({i+1}/{total_sections})"
                    )

                except Exception as e:
                    logger.warning(f"扩写章节 '{section}' 失败: {e}")
                    state['section_contents'][section] = f"[扩写失败: {str(e)}]"
                    continue

            state['draft_content'] = full_content.strip()

            add_system_message(
                state,
                "文章初稿生成完成，等待用户审核"
            )

            logger.info("内容扩写完成")
            return state

        except Exception as e:
            logger.error(f"内容扩写失败: {e}")
            add_error_message(state, f"内容扩写失败: {e}")
            return state

    def _user_review_node(self, state: ArticleWritingState) -> ArticleWritingState:
        """
        用户审核节点

        Args:
            state: 当前状态

        Returns:
            更新后的状态
        """
        logger.info("等待用户审核...")

        # 在实际应用中，这里会暂停工作流，等待用户输入
        # 这里简化处理，直接标记为需要优化或完成

        if not state['user_feedback']:
            # 如果没有用户反馈，默认完成
            state['user_approved'] = True
            add_system_message(
                state,
                "未收到用户反馈，文章将直接完成"
            )
        else:
            # 根据用户反馈决定
            approval_keywords = ['完成', 'ok', '好的', '通过', '满意']
            disapproval_keywords = ['修改', '调整', '优化', '改进', '重写']

            feedback_lower = state['user_feedback'].lower()

            if any(keyword in feedback_lower for keyword in approval_keywords):
                state['user_approved'] = True
                add_system_message(
                    state,
                    "用户批准文章，进入最终生成阶段"
                )
            elif any(keyword in feedback_lower for keyword in disapproval_keywords):
                state['user_approved'] = False
                add_system_message(
                    state,
                    "用户要求修改，进入内容优化阶段"
                )
            else:
                # 默认需要优化
                state['user_approved'] = False
                add_system_message(
                    state,
                    "收到用户反馈，进入内容优化阶段"
                )

        # 更新进度
        update_progress(
            state,
            WritingStage.USER_REVIEW.value,
            0.85
        )

        return state

    async def _content_refinement_node(self, state: ArticleWritingState) -> ArticleWritingState:
        """
        内容优化节点

        Args:
            state: 当前状态

        Returns:
            更新后的状态
        """
        logger.info("优化文章内容...")

        try:
            # 检查优化迭代次数
            if state['refinement_iteration'] >= self.max_refinement_iterations:
                add_system_message(
                    state,
                    f"已达到最大优化次数 ({self.max_refinement_iterations})，完成文章"
                )
                state['user_approved'] = True
                return state

            # 优化内容
            refined_content = await self.llm.refine_content(
                content=state['draft_content'],
                feedback=state['user_feedback'],
                context=state['retrieval_summary']
            )

            # 更新内容
            state['draft_content'] = refined_content
            state['refinement_iteration'] += 1

            add_system_message(
                state,
                f"内容优化完成 (第 {state['refinement_iteration']} 次)"
            )

            # 清空用户反馈，准备下一轮
            state['user_feedback'] = None

            # 更新进度
            refinement_progress = 0.85 + (state['refinement_iteration'] * 0.05)
            update_progress(
                state,
                WritingStage.CONTENT_REFINEMENT.value,
                min(refinement_progress, 0.95)
            )

            logger.info(f"内容优化完成，第 {state['refinement_iteration']} 次迭代")
            return state

        except Exception as e:
            logger.error(f"内容优化失败: {e}")
            add_error_message(state, f"内容优化失败: {e}")
            return state

    def _finalization_node(self, state: ArticleWritingState) -> ArticleWritingState:
        """
        最终生成节点

        Args:
            state: 当前状态

        Returns:
            更新后的状态
        """
        logger.info("生成最终文档...")

        try:
            # 生成最终内容
            final_content = state['draft_content']

            # 只输出可直接编辑和发布的正文，运行元信息放在响应 metadata 中
            header = f"# {state['topic']}\n\n"
            state['final_content'] = header + final_content

            # 设置最终元数据
            state['final_metadata'] = {
                'topic': state['topic'],
                'doc_type': state['doc_type'],
                'outline': state['outline'],
                'sections_count': len(state['outline_sections']),
                'refinement_iterations': state['refinement_iteration'],
                'knowledge_sources': len(state['knowledge_results']),
                'created_at': state['created_at'],
                'completed_at': __import__('datetime').datetime.now().timestamp()
            }

            # 更新进度
            update_progress(
                state,
                WritingStage.COMPLETED.value,
                1.0
            )

            add_system_message(
                state,
                "文章生成完成！"
            )

            logger.info("最终文档生成完成")
            return state

        except Exception as e:
            logger.error(f"最终文档生成失败: {e}")
            add_error_message(state, f"最终文档生成失败: {e}")
            return state

    def _should_refine_or_finalize(self, state: ArticleWritingState) -> str:
        """
        决定是否需要优化还是直接完成

        Args:
            state: 当前状态

        Returns:
            "refine" 或 "finalize"
        """
        if state['user_approved']:
            return "finalize"
        elif state['refinement_iteration'] >= self.max_refinement_iterations:
            return "finalize"
        else:
            return "refine"

    def _parse_outline_sections(self, outline: str) -> List[str]:
        """
        解析大纲，提取章节列表

        Args:
            outline: 大纲文本

        Returns:
            章节标题列表
        """
        sections = []

        # 匹配 Markdown 标题
        lines = outline.split('\n')
        for line in lines:
            line = line.strip()
            # 匹配 ## 章节标题
            if line.startswith('##'):
                title = line.lstrip('#').strip()
                if title and title not in ['大纲', '目录', '目录']:
                    sections.append(title)
            # 匹配数字编号 (1. 第一章)
            elif re.match(r'^\d+\.', line):
                title = re.sub(r'^\d+\.\s*', '', line).strip()
                if title:
                    sections.append(title)

        # 如果没有找到章节，尝试其他格式
        if not sections:
            # 按段落分割
            paragraphs = [p.strip() for p in outline.split('\n\n') if p.strip()]
            sections = [p[:50] for p in paragraphs[:self.max_outline_sections]]

        return sections[:self.max_outline_sections]

    async def run(
        self,
        topic: str,
        doc_type: str = "blog",
        user_requirements: str = "",
        use_knowledge: bool = True
    ) -> ArticleWritingState:
        """
        运行完整的工作流

        Args:
            topic: 文章主题
            doc_type: 文档类型
            user_requirements: 用户要求

        Returns:
            最终状态
        """
        try:
            # 创建初始状态
            initial_state = create_initial_state(
                topic=topic,
                doc_type=doc_type,
                user_requirements=user_requirements,
                use_knowledge=use_knowledge
            )

            # 创建并运行工作流
            workflow = self.create_graph()
            final_state = await workflow.ainvoke(initial_state)

            logger.info(f"工作流完成，最终阶段: {final_state['current_stage']}")
            return final_state

        except Exception as e:
            logger.error(f"工作流执行失败: {e}")
            raise


# 便捷函数
def create_article_writing_workflow(
    vector_store,
    llm,
    **config
) -> ArticleWritingWorkflow:
    """
    创建文章写作工作流的便捷函数

    Args:
        vector_store: 向量数据库实例
        llm: 大语言模型实例
        **config: 配置参数

    Returns:
        ArticleWritingWorkflow 实例
    """
    return ArticleWritingWorkflow(
        vector_store=vector_store,
        llm=llm,
        config=config
    )


if __name__ == "__main__":
    import asyncio
    import logging

    # 设置日志
    logging.basicConfig(level=logging.INFO)

    async def test_workflow():
        print("=" * 50)
        print("文章写作工作流测试")
        print("=" * 50)

        try:
            # 这里需要实际的 vector_store 和 llm 实例
            # 测试需要先启动相关服务

            print("\n工作流测试需要:")
            print("1. Qdrant 服务运行中")
            print("2. BGE-M3 模型已下载")
            print("3. DeepSeek API 密钥已设置")
            print("4. 向量数据库中有相关数据")

            print("\n请确保以上条件满足后运行完整测试")

            # 测试状态创建
            from .state import create_initial_state, get_state_summary

            state = create_initial_state(
                topic="Docker 容器技术入门",
                doc_type="tutorial",
                user_requirements="适合初学者，包含实例"
            )

            print("\n初始状态:")
            summary = get_state_summary(state)
            for key, value in summary.items():
                print(f"  {key}: {value}")

        except Exception as e:
            print(f"\n测试失败: {e}")
            import traceback
            traceback.print_exc()

    # 运行测试
    asyncio.run(test_workflow())

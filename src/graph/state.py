"""
LangGraph 状态定义
定义文章写作工作流的状态结构
"""
from typing import TypedDict, List, Dict, Any, Optional
from datetime import datetime
import enum


class DocType(str, enum.Enum):
    """文档类型枚举"""
    BLOG = "blog"
    TUTORIAL = "tutorial"
    TECHNICAL = "technical"
    ARTICLE = "article"
    DOCUMENTATION = "documentation"


class WritingStage(str, enum.Enum):
    """写作阶段枚举"""
    INIT = "init"
    KNOWLEDGE_RETRIEVAL = "knowledge_retrieval"
    OUTLINE_GENERATION = "outline_generation"
    CONTENT_EXPANSION = "content_expansion"
    USER_REVIEW = "user_review"
    CONTENT_REFINEMENT = "content_refinMENT"
    FINALIZATION = "finalization"
    COMPLETED = "completed"


class ArticleWritingState(TypedDict):
    """
    文章写作工作流状态

    包含整个写作过程中的所有状态信息
    """

    # 基本信息
    topic: str                      # 文章主题
    doc_type: str                   # 文档类型
    user_requirements: str         # 用户具体要求
    use_knowledge: bool            # 是否使用本地知识库

    # 知识检索
    knowledge_results: List[Dict[str, Any]]  # 检索到的相关知识
    retrieval_summary: str         # 检索结果摘要

    # 大纲生成
    outline: Optional[str]         # 文章大纲
    outline_sections: List[str]    # 大纲章节列表
    current_section_index: int     # 当前章节索引

    # 内容生成
    current_section: Optional[str]  # 当前章节标题
    draft_content: Optional[str]    # 初稿内容
    section_contents: Dict[str, str]  # 各章节内容映射

    # 用户交互
    user_feedback: Optional[str]    # 用户反馈
    user_approved: bool             # 用户是否批准
    refinement_iteration: int       # 优化迭代次数

    # 最终结果
    final_content: Optional[str]    # 最终内容
    final_metadata: Dict[str, Any]  # 最终元数据

    # 系统状态
    current_stage: str              # 当前写作阶段
    error_message: Optional[str]    # 错误信息
    progress: float                 # 进度 (0.0 - 1.0)

    # 消息历史
    messages: List[Dict[str, Any]]  # 消息历史记录

    # 时间戳
    created_at: float               # 创建时间
    updated_at: float               # 更新时间


def create_initial_state(
    topic: str,
    doc_type: str = "blog",
    user_requirements: str = "",
    use_knowledge: bool = True
) -> ArticleWritingState:
    """
    创建初始状态

    Args:
        topic: 文章主题
        doc_type: 文档类型
        user_requirements: 用户要求

    Returns:
        初始状态字典
    """
    current_time = datetime.now().timestamp()

    return {
        # 基本信息
        "topic": topic,
        "doc_type": doc_type,
        "user_requirements": user_requirements,
        "use_knowledge": use_knowledge,

        # 知识检索
        "knowledge_results": [],
        "retrieval_summary": "",

        # 大纲生成
        "outline": None,
        "outline_sections": [],
        "current_section_index": 0,

        # 内容生成
        "current_section": None,
        "draft_content": None,
        "section_contents": {},

        # 用户交互
        "user_feedback": None,
        "user_approved": False,
        "refinement_iteration": 0,

        # 最终结果
        "final_content": None,
        "final_metadata": {},

        # 系统状态
        "current_stage": WritingStage.INIT.value,
        "error_message": None,
        "progress": 0.0,

        # 消息历史
        "messages": [],

        # 时间戳
        "created_at": current_time,
        "updated_at": current_time
    }


def update_progress(state: ArticleWritingState, stage: str, progress: float):
    """
    更新工作流进度

    Args:
        state: 当前状态
        stage: 当前阶段
        progress: 进度值 (0.0 - 1.0)

    Returns:
        更新后的状态
    """
    state["current_stage"] = stage
    state["progress"] = progress
    state["updated_at"] = datetime.now().timestamp()

    # 添加进度消息
    state["messages"].append({
        "type": "progress",
        "stage": stage,
        "progress": progress,
        "timestamp": state["updated_at"]
    })

    return state


def add_system_message(state: ArticleWritingState, content: str):
    """
    添加系统消息

    Args:
        state: 当前状态
        content: 消息内容

    Returns:
        更新后的状态
    """
    state["messages"].append({
        "type": "system",
        "content": content,
        "timestamp": datetime.now().timestamp()
    })
    state["updated_at"] = datetime.now().timestamp()

    return state


def add_error_message(state: ArticleWritingState, error: str):
    """
    添加错误消息

    Args:
        state: 当前状态
        error: 错误信息

    Returns:
        更新后的状态
    """
    state["error_message"] = error
    state["messages"].append({
        "type": "error",
        "content": error,
        "timestamp": datetime.now().timestamp()
    })
    state["updated_at"] = datetime.now().timestamp()

    return state


def get_state_summary(state: ArticleWritingState) -> Dict[str, Any]:
    """
    获取状态摘要

    Args:
        state: 当前状态

    Returns:
        状态摘要
    """
    return {
        "topic": state["topic"],
        "doc_type": state["doc_type"],
        "current_stage": state["current_stage"],
        "progress": state["progress"],
        "has_outline": state["outline"] is not None,
        "sections_count": len(state["outline_sections"]),
        "current_section": state["current_section"],
        "has_draft": state["draft_content"] is not None,
        "is_completed": state["current_stage"] == WritingStage.COMPLETED.value,
        "error": state["error_message"],
        "created_at": datetime.fromtimestamp(state["created_at"]).isoformat(),
        "updated_at": datetime.fromtimestamp(state["updated_at"]).isoformat()
    }

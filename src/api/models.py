"""
API 请求和响应数据模型
"""
from typing import List, Dict, Any, Optional, Literal
from pydantic import BaseModel, Field, field_validator
from datetime import datetime


# ==================== 通用响应模型 ====================

class ErrorResponse(BaseModel):
    """错误响应"""
    error: str = Field(..., description="错误信息")
    details: Optional[str] = Field(None, description="详细错误信息")
    status_code: int = Field(..., description="HTTP 状态码")


class HealthResponse(BaseModel):
    """健康检查响应"""
    status: str = Field(..., description="服务状态: healthy/unhealthy")
    message: str = Field(..., description="状态消息")
    version: str = Field(..., description="API 版本")


class SuccessResponse(BaseModel):
    """成功响应"""
    success: bool = Field(True, description="操作是否成功")
    message: str = Field(..., description="响应消息")


# ==================== 文章写作模型 ====================

class ArticleRequest(BaseModel):
    """文章写作请求"""
    topic: str = Field(..., min_length=1, max_length=500, description="文章主题")
    doc_type: Literal["blog", "tutorial", "technical", "article"] = Field(
        "blog", description="文档类型"
    )
    user_requirements: str = Field("", max_length=1000, description="用户特殊要求")
    max_refinement_iterations: Optional[int] = Field(
        3, ge=1, le=10, description="最大精炼迭代次数"
    )
    use_rag: bool = Field(True, description="是否使用 RAG 检索增强")


class ArticleResponse(BaseModel):
    """文章写作响应"""
    success: bool = Field(..., description="是否成功")
    topic: str = Field(..., description="文章主题")
    doc_type: str = Field(..., description="文档类型")
    final_content: Optional[str] = Field(None, description="最终文章内容")
    outline: Optional[List[Dict[str, Any]]] = Field(None, description="文章大纲")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="元数据")
    messages: List[str] = Field(default_factory=list, description="处理消息")
    error: Optional[str] = Field(None, description="错误信息")
    processing_time: Optional[float] = Field(None, description="处理时间（秒）")


class ArticleSource(BaseModel):
    """文章生成时实际命中的本地知识来源。"""
    document_id: str = Field(..., description="知识库文档 ID")
    title: str = Field(..., description="来源标题")
    excerpt: str = Field(..., description="命中的内容片段")
    score: float = Field(..., description="语义相关度")
    file_path: Optional[str] = Field(None, description="本地文件路径")


class ArticleGenerateRequest(BaseModel):
    """MVP 文章生成请求。"""
    topic: str = Field(..., min_length=1, max_length=500, description="文章主题")
    article_type: Literal["blog", "tutorial", "technical", "article"] = Field(
        "article", description="文章类型"
    )
    requirements: str = Field("", max_length=2000, description="写作要求")
    use_knowledge: bool = Field(True, description="是否使用本地知识库")


class ArticleGenerateResponse(BaseModel):
    """带知识来源的文章生成结果。"""
    success: bool
    topic: str
    article_type: str
    article: Optional[str] = None
    outline: List[Dict[str, Any]] = Field(default_factory=list)
    sources: List[ArticleSource] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    warnings: List[str] = Field(default_factory=list)
    processing_time: Optional[float] = None
    error: Optional[str] = None


class ArticleRevisionRequest(BaseModel):
    """根据反馈修改已有文章。"""
    content: str = Field(..., min_length=1, max_length=200000, description="当前文章")
    instruction: str = Field(..., min_length=1, max_length=2000, description="修改要求")
    topic: str = Field("", max_length=500, description="文章主题，用于检索相关资料")
    use_knowledge: bool = Field(True, description="修改时是否参考本地知识库")
    preserve_facts: bool = Field(True, description="是否严格保留事实与数据")


class ArticleRevisionResponse(BaseModel):
    """文章修改结果。"""
    success: bool
    article: Optional[str] = None
    sources: List[ArticleSource] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    processing_time: Optional[float] = None
    error: Optional[str] = None


# ==================== 数据同步模型 ====================

class SyncRequest(BaseModel):
    """数据同步请求"""
    source: Optional[str] = Field(None, description="指定数据源，null 表示同步所有")
    batch_size: int = Field(100, ge=1, le=1000, description="批处理大小")
    max_retries: int = Field(3, ge=0, le=10, description="最大重试次数")
    incremental: bool = Field(False, description="是否增量同步")


class SyncResultDetail(BaseModel):
    """单个数据源同步结果"""
    success: bool = Field(..., description="是否成功")
    documents_synced: int = Field(0, description="同步的文档数量")
    errors: int = Field(0, description="错误数量")
    message: Optional[str] = Field(None, description="结果消息")
    error: Optional[str] = Field(None, description="错误信息")


class SyncResponse(BaseModel):
    """数据同步响应"""
    success: bool = Field(..., description="是否成功")
    total_documents: int = Field(0, description="总文档数")
    total_errors: int = Field(0, description="总错误数")
    duration: float = Field(..., description="耗时（秒）")
    sources_synced: int = Field(..., description="同步的数据源数量")
    details: Dict[str, SyncResultDetail] = Field(default_factory=dict, description="详细结果")
    timestamp: str = Field(..., description="同步时间戳")


class DataSourceStatus(BaseModel):
    """数据源状态"""
    name: str = Field(..., description="数据源名称")
    available: bool = Field(..., description="是否可用")
    last_sync_time: Optional[datetime] = Field(None, description="上次同步时间")
    total_documents: int = Field(0, description="文档总数")
    errors: int = Field(0, description="错误数")
    config: Dict[str, Any] = Field(default_factory=dict, description="配置信息")


class DataSourcesResponse(BaseModel):
    """数据源列表响应"""
    success: bool = Field(..., description="是否成功")
    sources: List[DataSourceStatus] = Field(default_factory=list, description="数据源列表")
    total: int = Field(..., description="数据源总数")


# ==================== 文档管理模型 ====================

class DocumentMetadata(BaseModel):
    """文档元数据"""
    title: str = Field(..., description="文档标题")
    source: str = Field(..., description="数据源")
    file_path: Optional[str] = Field(None, description="文件路径")
    file_type: Optional[str] = Field(None, description="文件类型")
    file_size: Optional[int] = Field(None, description="文件大小（字节）")
    created_at: Optional[float] = Field(None, description="创建时间戳")
    modified_at: Optional[float] = Field(None, description="修改时间戳")


class Document(BaseModel):
    """文档对象"""
    id: str = Field(..., description="文档ID")
    content: str = Field(..., description="文档内容")
    metadata: DocumentMetadata = Field(..., description="元数据")


class DocumentUploadRequest(BaseModel):
    """文档上传请求"""
    content: str = Field(..., min_length=1, max_length=1000000, description="文档内容")
    title: str = Field(..., min_length=1, max_length=500, description="文档标题")
    source: str = Field("api", description="数据源标识")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="额外元数据")


class DocumentUploadResponse(BaseModel):
    """文档上传响应"""
    success: bool = Field(..., description="是否成功")
    document_id: str = Field(..., description="文档ID")
    message: str = Field(..., description="响应消息")


class DocumentDeleteRequest(BaseModel):
    """文档删除请求"""
    document_ids: List[str] = Field(..., min_length=1, description="文档ID列表")


class DocumentDeleteResponse(BaseModel):
    """文档删除响应"""
    success: bool = Field(..., description="是否成功")
    deleted_count: int = Field(..., description="删除的文档数量")
    message: str = Field(..., description="响应消息")


class DocumentListResponse(BaseModel):
    """文档列表响应"""
    success: bool = Field(..., description="是否成功")
    documents: List[Document] = Field(default_factory=list, description="文档列表")
    total: int = Field(..., description="文档总数")


# ==================== MVP 知识库模型 ====================

class KnowledgeDocument(BaseModel):
    """知识库中的本地文档摘要。"""
    id: str
    title: str
    source: str
    excerpt: str = ""
    file_path: Optional[str] = None
    file_type: Optional[str] = None
    updated_at: Optional[float] = None


class KnowledgeDocumentListResponse(BaseModel):
    success: bool = True
    documents: List[KnowledgeDocument] = Field(default_factory=list)
    total: int = 0


class KnowledgeSyncResponse(BaseModel):
    success: bool
    added_or_updated: int = 0
    failed: int = 0
    duration: float = 0.0
    message: str


class KnowledgeDeleteResponse(BaseModel):
    success: bool
    document_id: str
    message: str


# ==================== 搜索模型 ====================

class SearchRequest(BaseModel):
    """搜索请求"""
    query: str = Field(..., min_length=1, max_length=500, description="查询文本")
    top_k: int = Field(5, ge=1, le=50, description="返回结果数量")
    score_threshold: float = Field(0.0, ge=0.0, le=1.0, description="相似度阈值")
    source_filter: Optional[str] = Field(None, description="数据源过滤")
    metadata_filter: Optional[Dict[str, Any]] = Field(None, description="元数据过滤条件")


class SearchResult(BaseModel):
    """搜索结果"""
    id: str = Field(..., description="文档ID")
    content: str = Field(..., description="文档内容")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="元数据")
    score: float = Field(..., description="相似度得分")
    title: Optional[str] = Field(None, description="文档标题")


class SearchResponse(BaseModel):
    """搜索响应"""
    success: bool = Field(..., description="是否成功")
    query: str = Field(..., description="查询文本")
    results: List[SearchResult] = Field(default_factory=list, description="搜索结果")
    total: int = Field(..., description="结果数量")
    search_time: Optional[float] = Field(None, description="搜索耗时（秒）")


# ==================== 系统管理模型 ====================

class SystemStats(BaseModel):
    """系统统计信息"""
    collection_name: str = Field(..., description="集合名称")
    document_count: int = Field(..., description="文档数量")
    vector_size: int = Field(..., description="向量维度")
    distance: str = Field(..., description="距离度量方式")
    status: str = Field(..., description="集合状态")
    available_data_sources: List[str] = Field(default_factory=list, description="可用数据源")
    data_sources_status: Dict[str, Any] = Field(default_factory=dict, description="数据源状态")


class SystemStatsResponse(BaseModel):
    """系统统计响应"""
    success: bool = Field(..., description="是否成功")
    stats: SystemStats = Field(..., description="统计信息")


class ConfigUpdateRequest(BaseModel):
    """配置更新请求"""
    section: str = Field(..., description="配置节名称")
    config: Dict[str, Any] = Field(..., description="配置内容")


class ConfigUpdateResponse(BaseModel):
    """配置更新响应"""
    success: bool = Field(..., description="是否成功")
    message: str = Field(..., description="响应消息")
    updated_config: Dict[str, Any] = Field(default_factory=dict, description="更新后的配置")


class CollectionManagementRequest(BaseModel):
    """集合管理请求"""
    action: Literal["clear", "recreate", "delete"] = Field(..., description="操作类型")
    confirm: bool = Field(False, description="确认操作")


class CollectionManagementResponse(BaseModel):
    """集合管理响应"""
    success: bool = Field(..., description="是否成功")
    action: str = Field(..., description="执行的操作")
    message: str = Field(..., description="响应消息")

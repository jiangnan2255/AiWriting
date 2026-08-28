# 本知写作 MVP

把本地资料转化为有来源、可修改的文章。

## 核心流程

1. 将 Markdown、文本、PDF、Word 或 PPT 文件放入 `data/local_docs/`。
2. 在“本地知识库”页面同步资料，系统使用 BGE-M3 建立 Qdrant 向量索引。
3. 输入文章主题和写作要求，系统检索本地资料并通过 DeepSeek 生成文章。
4. 查看本次使用的资料来源，并继续提出修改要求。

当前公开产品能力刻意保持精简：本地知识库管理、文章生成和文章修改。原有搜索、批量任务、多数据源和系统管理模块没有注册为公开 API。

## 技术栈

- 后端：FastAPI、LangGraph
- 前端：React、Vite、Tailwind CSS、Framer Motion
- 嵌入模型：BGE-M3
- 向量数据库：Qdrant
- 生成模型：DeepSeek API

## 本地启动

### 1. 配置模型密钥

```bash
export DEEPSEEK_API_KEY=your_deepseek_api_key
```

也可以把它写入项目根目录的 `.env`。

### 2. 启动 Qdrant

```bash
docker compose up -d qdrant
```

### 3. 启动后端

```bash
source venv/bin/activate
pip install -r requirements.txt
python -m uvicorn src.api.app:app --host 0.0.0.0 --port 8000 --reload
```

后端地址：

- 健康检查：http://localhost:8000/health
- Swagger 文档：http://localhost:8000/docs

### 4. 启动前端

```bash
cd frontend
npm install
npm run dev
```

前端地址：http://localhost:3000

## MVP API

### 健康检查

```http
GET /health
```

### 同步本地知识库

```http
POST /api/v1/knowledge/sync
```

### 查看知识库文档

```http
GET /api/v1/knowledge/documents?limit=100
```

### 删除知识库索引

```http
DELETE /api/v1/knowledge/documents/{document_id}
```

该操作只删除 Qdrant 索引，不删除磁盘上的原文件。再次同步后，只要原文件仍然存在，它会重新进入知识库。

### 生成文章

```http
POST /api/v1/articles/generate
Content-Type: application/json

{
  "topic": "个人知识库为什么比通用 AI 更适合写作",
  "article_type": "article",
  "requirements": "面向独立开发者，1500 字，观点鲜明",
  "use_knowledge": true
}
```

返回内容包含：

- `article`：可直接修改的文章初稿
- `outline`：文章大纲
- `sources`：命中的本地资料、内容片段和相关度
- `warnings`：事实核验和 AI 内容标识提醒

### 修改文章

```http
POST /api/v1/articles/revise
Content-Type: application/json

{
  "content": "现有文章内容",
  "instruction": "开头更有冲突感，压缩第三部分",
  "topic": "文章主题",
  "use_knowledge": true,
  "preserve_facts": true
}
```

## 配置本地资料目录

默认目录是：

```yaml
data_sources:
  local_files:
    enabled: true
    directory: "./data/local_docs"
```

支持的格式由 `config.yaml` 中的 `supported_extensions` 控制。

## 验证

```bash
venv/bin/python -m pytest -q
cd frontend && npm run build
```

真实生成还需要正在运行的 Qdrant、本地嵌入模型和有效的 DeepSeek API Key。

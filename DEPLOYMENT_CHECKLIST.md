# 🚀 线上部署检查清单

## ✅ 项目清理完成

### 删除的文件和目录
- ❌ 测试文件: `test_api.py`, `test_article_fix.py`, `test_search_fix.py`
- ❌ 无关文档: `API_README.md`, `PROJECT_STRUCTURE.md`, `分步骤验证指南.md`, `LangChain文档处理指南.md`, `学习指南-流程图.md`
- ❌ 临时目录: `tests/`, `scripts/`, `config/`
- ❌ IDE配置: `.idea/`, `.vscode/`
- ❌ 重复依赖: `requirements_api.txt`
- ❌ 临时数据: `data/qdrant/`, `data/local_docs/*.md`

### 保留的核心文件
- ✅ API 主应用: `src/api/app.py`, `src/api/models.py`, `src/api/routers/`
- ✅ 核心模块: `src/embeddings/`, `src/llm/`, `src/vector_store/`, `src/data_sources/`, `src/sync/`, `src/graph/`
- ✅ 配置文件: `config.yaml`, `config.production.yaml`, `.env.example`
- ✅ 部署文件: `Dockerfile`, `docker-compose.yml`, `requirements.txt`, `run_api.sh`
- ✅ 文档: `README.md`, `QUICKSTART.md`, `.gitignore`

## 📋 部署前检查

### 1. 环境配置
- [ ] 复制 `.env.example` 为 `.env`
- [ ] 设置 `QDRANT_URL` 环境变量
- [ ] 设置 `LLM_API_KEY` 环境变量
- [ ] 配置 CORS 允许的域名
- [ ] 设置日志级别（生产环境使用 `INFO` 或 `WARNING`）

### 2. 依赖安装
- [ ] 确保已安装 Python 3.8+
- [ ] 运行 `pip install -r requirements.txt`
- [ ] 检查 BGE-M3 模型是否下载成功
- [ ] 验证所有依赖版本兼容性

### 3. 服务部署
- [ ] 启动 Qdrant 服务: `docker-compose up -d qdrant`
- [ ] 验证 Qdrant 健康状态: `curl http://localhost:6333/health`
- [ ] 启动 API 服务: `python3 -m uvicorn src.api.app:app --host 0.0.0.0 --port 8000`
- [ ] 验证 API 健康检查: `curl http://localhost:8000/health`

### 4. 功能验证
- [ ] 测试文档上传: `POST /api/v1/documents/upload`
- [ ] 测试语义搜索: `POST /api/v1/search/semantic`
- [ ] 测试数据同步: `POST /api/v1/sync/start`
- [ ] 测试文章写作: `POST /api/v1/articles/write`

### 5. 安全配置
- [ ] 修改默认密码和 API 密钥
- [ ] 配置 HTTPS（生产环境）
- [ ] 设置防火墙规则
- [ ] 配置日志监控
- [ ] 设置资源限制

## 🐳 Docker 部署

### 1. 构建镜像
```bash
docker build -t article-assistant-api:latest .
```

### 2. 运行容器
```bash
docker-compose up -d
```

### 3. 查看日志
```bash
docker-compose logs -f api
```

### 4. 停止服务
```bash
docker-compose down
```

## 🔍 健康检查

### 服务状态检查
```bash
# Qdrant 健康检查
curl http://localhost:6333/health

# API 健康检查
curl http://localhost:8000/health

# 系统统计
curl http://localhost:8000/api/v1/system/stats
```

### 数据存储检查
```bash
# 检查向量数据库
curl http://localhost:6333/collections/article_assistant

# 检查文档数量
curl http://localhost:8000/api/v1/system/stats
```

## 📊 性能监控

### 系统资源监控
- [ ] CPU 使用率监控
- [ ] 内存使用监控
- [ ] 磁盘空间检查
- [ ] 网络连接监控

### 应用监控
- [ ] 请求响应时间
- [ ] 错误率监控
- [ ] 并发连接数
- [ ] 向量数据库性能

## 🔧 故障排查

### 常见问题

1. **Qdrant 连接失败**
   - 检查 Qdrant 服务状态
   - 验证网络连接
   - 检查防火墙设置

2. **模型加载失败**
   - 检查磁盘空间
   - 验证网络连接（模型下载）
   - 检查 GPU 驱动（GPU 模式）

3. **API 响应慢**
   - 检查系统资源
   - 优化嵌入模型配置
   - 增加批处理大小

4. **内存不足**
   - 减少 batch_size
   - 启用 FP16 精度
   - 使用 GPU 加速

## 📞 支持资源

- 📖 完整文档: [README.md](README.md)
- 🚀 快速开始: [QUICKSTART.md](QUICKSTART.md)
- ⚙️ 生产配置: [config.production.yaml](config.production.yaml)

---

**✅ 项目已准备好进行线上部署！**
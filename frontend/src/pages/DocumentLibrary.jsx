import React, { useEffect, useMemo, useState } from 'react';
import { motion } from 'framer-motion';
import apiService from '../services/api';

const DocumentLibrary = () => {
  const [documents, setDocuments] = useState([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [isLoading, setIsLoading] = useState(true);
  const [isSyncing, setIsSyncing] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  const fetchDocuments = async () => {
    setError('');
    try {
      const response = await apiService.knowledge.list();
      setDocuments(response.documents || []);
    } catch (requestError) {
      setError(requestError.message || '获取知识库失败');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchDocuments();
  }, []);

  const handleSync = async () => {
    setIsSyncing(true);
    setError('');
    setMessage('');
    try {
      const response = await apiService.knowledge.sync();
      setMessage(response.message);
      await fetchDocuments();
    } catch (requestError) {
      setError(requestError.message || '同步本地资料失败');
    } finally {
      setIsSyncing(false);
    }
  };

  const handleDelete = async (documentId) => {
    setError('');
    try {
      const response = await apiService.knowledge.delete(documentId);
      setDocuments((current) => current.filter((item) => item.id !== documentId));
      setMessage(response.message);
    } catch (requestError) {
      setError(requestError.message || '删除索引失败');
    }
  };

  const filteredDocuments = useMemo(() => {
    const query = searchQuery.trim().toLowerCase();
    if (!query) return documents;
    return documents.filter((document) =>
      document.title?.toLowerCase().includes(query)
      || document.excerpt?.toLowerCase().includes(query)
      || document.file_path?.toLowerCase().includes(query)
    );
  }, [documents, searchQuery]);

  return (
    <div className="min-h-screen bg-[#0a1628] py-16 px-4 sm:px-6 lg:px-8">
      <div className="max-w-6xl mx-auto">
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className="text-center mb-12"
        >
          <h1 className="text-4xl md:text-5xl font-bold text-[#f5f0e6] mb-4 font-['Playfair_Display']">
            本地知识库
          </h1>
          <p className="text-[#f5f0e6]/70 text-lg max-w-2xl mx-auto">
            扫描配置目录中的资料，为文章生成提供可信依据。本页面只管理索引，不会删除本地原文件。
          </p>
        </motion.div>

        <div className="bg-[#0a1628]/80 border border-[#c9a959]/20 rounded-2xl p-6 mb-8">
          <div className="flex flex-col md:flex-row gap-4">
            <input
              value={searchQuery}
              onChange={(event) => setSearchQuery(event.target.value)}
              placeholder="按标题、内容或文件路径筛选…"
              className="flex-1 px-4 py-3 bg-[#0a1628] border border-[#c9a959]/30 rounded-lg text-[#f5f0e6] placeholder-[#f5f0e6]/40 focus:outline-none focus:border-[#c9a959]"
            />
            <button
              onClick={handleSync}
              disabled={isSyncing}
              className="px-7 py-3 bg-gradient-to-r from-[#c9a959] to-[#f8d39c] text-[#0a1628] font-semibold rounded-lg disabled:opacity-50"
            >
              {isSyncing ? '正在扫描并建立索引…' : '同步本地资料'}
            </button>
          </div>
          <p className="text-[#f5f0e6]/45 text-sm mt-3">
            当前已索引 {documents.length} 个文档；资料目录由 config.yaml 的 data_sources.local_files.directory 配置。
          </p>
        </div>

        {message && (
          <div className="mb-6 bg-emerald-900/20 border border-emerald-500/30 rounded-lg p-4 text-emerald-200">
            {message}
          </div>
        )}
        {error && (
          <div className="mb-6 bg-red-900/20 border border-red-500/30 rounded-lg p-4 text-red-200">
            {error}
          </div>
        )}

        {isLoading ? (
          <div className="text-center py-16 text-[#f5f0e6]/60">正在读取知识库…</div>
        ) : filteredDocuments.length === 0 ? (
          <div className="text-center py-16 border border-dashed border-[#c9a959]/25 rounded-2xl">
            <div className="text-5xl mb-4">📚</div>
            <h2 className="text-xl text-[#f5f0e6] font-semibold mb-2">知识库还是空的</h2>
            <p className="text-[#f5f0e6]/55 mb-6">
              把资料放进本地目录，然后点击“同步本地资料”。
            </p>
            <button
              onClick={handleSync}
              className="px-6 py-3 border border-[#c9a959]/40 text-[#c9a959] rounded-lg"
            >
              立即同步
            </button>
          </div>
        ) : (
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            {filteredDocuments.map((document) => (
              <motion.div
                key={document.id}
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                className="bg-[#0a1628]/80 border border-[#c9a959]/20 rounded-xl p-6"
              >
                <div className="flex items-start justify-between gap-4">
                  <div className="text-3xl">📄</div>
                  <button
                    onClick={() => handleDelete(document.id)}
                    className="text-xs text-red-300/70 hover:text-red-300"
                  >
                    删除索引
                  </button>
                </div>
                <h3 className="text-[#f5f0e6] font-semibold mt-4 mb-2 line-clamp-2">
                  {document.title}
                </h3>
                <p className="text-[#f5f0e6]/55 text-sm line-clamp-4 min-h-[5rem]">
                  {document.excerpt || '暂无内容预览'}
                </p>
                <div className="mt-5 pt-4 border-t border-[#c9a959]/10 text-xs text-[#f5f0e6]/40">
                  <div>{document.file_type || '未知类型'}</div>
                  {document.file_path && (
                    <div className="truncate mt-1" title={document.file_path}>{document.file_path}</div>
                  )}
                </div>
              </motion.div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default DocumentLibrary;

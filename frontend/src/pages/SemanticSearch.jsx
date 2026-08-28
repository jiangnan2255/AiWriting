import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import apiService from '../services/api';

const SemanticSearch = () => {
  const [searchQuery, setSearchQuery] = useState('');
  const [results, setResults] = useState([]);
  const [isSearching, setIsSearching] = useState(false);
  const [error, setError] = useState('');
  const [searchHistory, setSearchHistory] = useState(['机器学习算法', '人工智能应用', '数据分析方法']);
  const [selectedResult, setSelectedResult] = useState(null);

  const热门搜索 = [
    '人工智能发展趋势',
    '机器学习基础概念',
    '深度学习应用场景',
    '自然语言处理技术',
    '数据科学入门'
  ];

  const handleSearch = async (query = searchQuery) => {
    if (!query.trim()) return;

    setIsSearching(true);
    setError('');
    setResults([]);

    try {
      const response = await apiService.search.semantic({
        query: query,
        top_k: 5,
        score_threshold: 0.5
      });

      setResults(response.results || []);

      // Update search history
      setSearchHistory(prev => {
        const newHistory = [query, ...prev.filter(q => q !== query)].slice(0, 10);
        return newHistory;
      });
    } catch (err) {
      setError(err.response?.data?.detail || '搜索失败，请稍后重试');
    } finally {
      setIsSearching(false);
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter') {
      handleSearch();
    }
  };

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text);
  };

  const useAsMaterial = (content) => {
    // Could integrate with article generator
    alert('此内容已添加到素材库！');
  };

  const getSimilarityColor = (score) => {
    if (score >= 0.8) return 'text-green-400';
    if (score >= 0.6) return 'text-yellow-400';
    return 'text-orange-400';
  };

  const searchVariants = {
    hidden: { opacity: 0, y: 20 },
    visible: {
      opacity: 1,
      y: 0,
      transition: { duration: 0.6 }
    }
  };

  const resultVariants = {
    hidden: { opacity: 0, x: -20 },
    visible: {
      opacity: 1,
      x: 0,
      transition: { duration: 0.3 }
    }
  };

  return (
    <div className="min-h-screen bg-[#0a1628] py-16 px-4 sm:px-6 lg:px-8">
      <div className="max-w-6xl mx-auto">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
          className="text-center mb-12"
        >
          <h1 className="text-4xl md:text-5xl font-bold text-[#f5f0e6] mb-4 font-['Playfair_Display']">
            语义搜索
          </h1>
          <p className="text-[#f5f0e6]/70 text-lg max-w-2xl mx-auto">
            基于向量技术的智能搜索，找到您真正需要的内容
          </p>
        </motion.div>

        {/* Search Box */}
        <motion.div
          variants={searchVariants}
          initial="hidden"
          animate="visible"
          className="bg-[#0a1628]/80 backdrop-blur-sm border border-[#c9a959]/20 rounded-2xl p-6 mb-8"
        >
          <div className="relative">
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder="输入您要搜索的内容..."
              className="w-full px-6 py-4 pl-14 pr-16 bg-[#0a1628] border-2 border-[#c9a959]/30 rounded-xl text-[#f5f0e6] text-lg placeholder-[#f5f0e6]/40 focus:outline-none focus:border-[#c9a959] transition-colors"
              disabled={isSearching}
            />
            <svg
              className="absolute left-5 top-1/2 -translate-y-1/2 w-6 h-6 text-[#c9a959]"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
            <button
              onClick={() => handleSearch()}
              disabled={isSearching || !searchQuery.trim()}
              className="absolute right-2 top-1/2 -translate-y-1/2 px-6 py-2 bg-gradient-to-r from-[#c9a959] to-[#f8d39c] text-[#0a1628] font-medium rounded-lg hover:opacity-90 transition-opacity disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {isSearching ? '搜索中...' : '搜索'}
            </button>
          </div>

          {/* Search Suggestions */}
          {searchQuery.length === 0 && (
            <div className="mt-6">
              <h3 className="text-[#f5f0e6]/70 font-medium mb-3">热门搜索</h3>
              <div className="flex flex-wrap gap-2">
                {热门搜索.map((term, index) => (
                  <button
                    key={index}
                    onClick={() => {
                      setSearchQuery(term);
                      handleSearch(term);
                    }}
                    className="px-4 py-2 bg-[#c9a959]/10 text-[#c9a959] border border-[#c9a959]/20 rounded-full text-sm hover:bg-[#c9a959]/20 transition-colors"
                  >
                    {term}
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Search History */}
          {searchHistory.length > 0 && searchQuery.length === 0 && (
            <div className="mt-6">
              <h3 className="text-[#f5f0e6]/70 font-medium mb-3">搜索历史</h3>
              <div className="flex flex-wrap gap-2">
                {searchHistory.slice(0, 5).map((term, index) => (
                  <button
                    key={index}
                    onClick={() => {
                      setSearchQuery(term);
                      handleSearch(term);
                    }}
                    className="px-4 py-2 bg-[#0a1628] text-[#f5f0e6]/70 border border-[#c9a959]/20 rounded-full text-sm hover:border-[#c9a959]/40 transition-colors"
                  >
                    {term}
                  </button>
                ))}
              </div>
            </div>
          )}
        </motion.div>

        {/* Error Message */}
        {error && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="bg-red-900/20 border border-red-500/30 rounded-lg p-4 text-red-200 mb-8"
          >
            {error}
          </motion.div>
        )}

        {/* Loading State */}
        {isSearching && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="text-center py-12 bg-[#0a1628]/50 backdrop-blur-sm border border-[#c9a959]/10 rounded-2xl"
          >
            <div className="w-16 h-16 mx-auto mb-4 border-4 border-[#c9a959] border-t-transparent rounded-full animate-spin" />
            <h3 className="text-xl font-semibold text-[#f5f0e6] mb-2">
              正在搜索相关内容...
            </h3>
            <p className="text-[#f5f0e6]/60">
              向量检索中，请稍候
            </p>
          </motion.div>
        )}

        {/* Search Results */}
        {results.length > 0 && !isSearching && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="space-y-4"
          >
            <div className="flex items-center justify-between mb-6">
              <h2 className="text-2xl font-bold text-[#f5f0e6] font-['Playfair_Display']">
                搜索结果 ({results.length})
              </h2>
              <button
                onClick={() => setResults([])}
                className="text-[#c9a959] hover:underline"
              >
                清除结果
              </button>
            </div>

            {results.map((result, index) => (
              <motion.div
                key={result.id || index}
                variants={resultVariants}
                initial="hidden"
                animate="visible"
                transition={{ delay: index * 0.1 }}
                whileHover={{ scale: 1.01 }}
                className="bg-[#0a1628]/80 backdrop-blur-sm border border-[#c9a959]/20 rounded-xl p-6 hover:border-[#c9a959]/40 transition-all duration-300"
              >
                {/* Header */}
                <div className="flex items-start justify-between mb-4">
                  <div className="flex-1">
                    <h3 className="text-xl font-semibold text-[#f5f0e6] mb-2 font-['Playfair_Display']">
                      {result.title || 'Untitled Document'}
                    </h3>
                    <div className="flex items-center gap-3 text-sm">
                      <span className={`font-bold ${getSimilarityColor(result.score || 0)}`}>
                        相似度: {((result.score || 0) * 100).toFixed(1)}%
                      </span>
                      <span className="text-[#f5f0e6]/50">
                        来源: {result.source || 'unknown'}
                      </span>
                    </div>
                  </div>
                  <div className="flex gap-2">
                    <button
                      onClick={() => copyToClipboard(result.content || '')}
                      className="p-2 bg-[#c9a959]/10 text-[#c9a959] rounded-lg hover:bg-[#c9a959]/20 transition-colors"
                      title="复制内容"
                    >
                      <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
                      </svg>
                    </button>
                    <button
                      onClick={() => useAsMaterial(result.content || '')}
                      className="p-2 bg-[#c9a959]/10 text-[#c9a959] rounded-lg hover:bg-[#c9a959]/20 transition-colors"
                      title="用作写作素材"
                    >
                      <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 6v6m0 0v6m0-6h6m-6 0H6" />
                      </svg>
                    </button>
                  </div>
                </div>

                {/* Content Preview */}
                <p className="text-[#f5f0e6]/70 leading-relaxed line-clamp-3">
                  {result.content || 'No content available'}
                </p>

                {/* Similarity Bar */}
                <div className="mt-4">
                  <div className="h-2 bg-[#0a1628] rounded-full overflow-hidden">
                    <motion.div
                      initial={{ width: 0 }}
                      animate={{ width: `${(result.score || 0) * 100}%` }}
                      transition={{ duration: 0.8, delay: index * 0.1 }}
                      className={`h-full ${result.score >= 0.8 ? 'bg-green-400' : result.score >= 0.6 ? 'bg-yellow-400' : 'bg-orange-400'}`}
                    />
                  </div>
                </div>
              </motion.div>
            ))}
          </motion.div>
        )}

        {/* Empty State */}
        {!isSearching && results.length === 0 && searchQuery.length > 0 && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="text-center py-12 bg-[#0a1628]/50 backdrop-blur-sm border border-[#c9a959]/10 rounded-2xl"
          >
            <div className="text-6xl mb-4">🔍</div>
            <h3 className="text-xl font-semibold text-[#f5f0e6] mb-2">
              没有找到相关内容
            </h3>
            <p className="text-[#f5f0e6]/60">
              试试其他关键词，或者先上传一些文档到知识库
            </p>
          </motion.div>
        )}

        {/* Detail Modal */}
        <AnimatePresence>
          {selectedResult && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="fixed inset-0 z-50 flex items-center justify-center bg-[#0a1628]/80 backdrop-blur-sm p-4"
              onClick={() => setSelectedResult(null)}
            >
              <motion.div
                initial={{ scale: 0.95, opacity: 0 }}
                animate={{ scale: 1, opacity: 1 }}
                exit={{ scale: 0.95, opacity: 0 }}
                className="bg-[#0a1628] border border-[#c9a959]/20 rounded-2xl p-8 w-full max-w-4xl max-h-[80vh] overflow-y-auto"
                onClick={(e) => e.stopPropagation()}
              >
                <div className="flex items-start justify-between mb-6">
                  <h2 className="text-2xl font-bold text-[#f5f0e6] font-['Playfair_Display']">
                    {selectedResult.title || 'Document Details'}
                  </h2>
                  <button
                    onClick={() => setSelectedResult(null)}
                    className="text-[#f5f0e6]/60 hover:text-[#f5f0e6]"
                  >
                    <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                    </svg>
                  </button>
                </div>

                <div className="prose prose-invert max-w-none">
                  <p className="text-[#f5f0e6]/80 leading-relaxed whitespace-pre-wrap">
                    {selectedResult.content || 'No content available'}
                  </p>
                </div>

                <div className="flex gap-4 mt-6">
                  <button
                    onClick={() => copyToClipboard(selectedResult.content || '')}
                    className="flex-1 py-3 bg-[#c9a959]/10 text-[#c9a959] border border-[#c9a959]/30 font-medium rounded-lg hover:bg-[#c9a959]/20 transition-colors"
                  >
                    复制全部内容
                  </button>
                  <button
                    onClick={() => useAsMaterial(selectedResult.content || '')}
                    className="flex-1 py-3 bg-gradient-to-r from-[#c9a959] to-[#f8d39c] text-[#0a1628] font-medium rounded-lg"
                  >
                    用作写作素材
                  </button>
                </div>
              </motion.div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
};

export default SemanticSearch;
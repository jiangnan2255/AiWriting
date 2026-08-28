import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import apiService from '../services/api';

const Dashboard = () => {
  const [stats, setStats] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState('');
  const [autoRefresh, setAutoRefresh] = useState(true);

  useEffect(() => {
    fetchStats();
    let interval;
    if (autoRefresh) {
      interval = setInterval(fetchStats, 30000); // Refresh every 30 seconds
    }
    return () => clearInterval(interval);
  }, [autoRefresh]);

  const fetchStats = async () => {
    try {
      const response = await apiService.system.getStats();
      setStats(response);
      setError('');
    } catch (err) {
      setError('获取系统状态失败');
    } finally {
      setIsLoading(false);
    }
  };

  const refreshData = () => {
    setIsLoading(true);
    fetchStats();
  };

  const containerVariants = {
    hidden: { opacity: 0 },
    visible: {
      opacity: 1,
      transition: {
        staggerChildren: 0.1
      }
    }
  };

  const itemVariants = {
    hidden: { opacity: 0, y: 20 },
    visible: {
      opacity: 1,
      y: 0,
      transition: { duration: 0.4 }
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'healthy':
        return 'text-green-400';
      case 'warning':
        return 'text-yellow-400';
      case 'error':
        return 'text-red-400';
      default:
        return 'text-gray-400';
    }
  };

  const getStatusBackground = (status) => {
    switch (status) {
      case 'healthy':
        return 'bg-green-900/20 border-green-500/30';
      case 'warning':
        return 'bg-yellow-900/20 border-yellow-500/30';
      case 'error':
        return 'bg-red-900/20 border-red-500/30';
      default:
        return 'bg-gray-900/20 border-gray-500/30';
    }
  };

  return (
    <div className="min-h-screen bg-[#0a1628] py-16 px-4 sm:px-6 lg:px-8">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
          className="flex flex-col md:flex-row justify-between items-start md:items-center mb-12"
        >
          <div>
            <h1 className="text-4xl md:text-5xl font-bold text-[#f5f0e6] mb-4 font-['Playfair_Display']">
              系统仪表板
            </h1>
            <p className="text-[#f5f0e6]/70 text-lg">
              实时监控系统状态和性能指标
            </p>
          </div>

          <div className="flex items-center gap-4 mt-4 md:mt-0">
            <button
              onClick={refreshData}
              disabled={isLoading}
              className="px-6 py-3 bg-gradient-to-r from-[#c9a959] to-[#f8d39c] text-[#0a1628] font-medium rounded-lg hover:opacity-90 transition-opacity disabled:opacity-50 disabled:cursor-not-allowed flex items-center"
            >
              <svg className={`w-5 h-5 mr-2 ${isLoading ? 'animate-spin' : ''}`} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
              </svg>
              刷新
            </button>

            <button
              onClick={() => setAutoRefresh(!autoRefresh)}
              className={`px-6 py-3 border-2 font-medium rounded-lg transition-all ${
                autoRefresh
                  ? 'bg-[#c9a959]/10 text-[#c9a959] border-[#c9a959]'
                  : 'bg-[#0a1628] text-[#f5f0e6]/70 border-[#c9a959]/30 hover:border-[#c9a959]/40'
              }`}
            >
              {autoRefresh ? '自动刷新: 开启' : '自动刷新: 关闭'}
            </button>
          </div>
        </motion.div>

        {/* Error Message */}
        {error && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="bg-red-900/20 border border-red-500/30 rounded-lg p-4 text-red-200 mb-8"
          >
            {error}
          </motion.div>
        )}

        {/* Loading State */}
        {isLoading && !stats && (
          <div className="text-center py-12">
            <div className="w-16 h-16 mx-auto mb-4 border-4 border-[#c9a959] border-t-transparent rounded-full animate-spin" />
            <p className="text-[#f5f0e6]/60">加载系统数据中...</p>
          </div>
        )}

        {/* Dashboard Content */}
        {stats && (
          <motion.div
            variants={containerVariants}
            initial="hidden"
            animate="visible"
            className="space-y-8"
          >
            {/* System Status Cards */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
              {[
                {
                  title: '系统状态',
                  value: stats.system_status || 'unknown',
                  icon: '🖥️',
                  status: stats.system_status || 'unknown'
                },
                {
                  title: '文档总数',
                  value: stats.total_documents || 0,
                  icon: '📄',
                  status: 'healthy'
                },
                {
                  title: '向量维度',
                  value: stats.vector_dimension || 'N/A',
                  icon: '🔢',
                  status: 'healthy'
                },
                {
                  title: 'API 响应时间',
                  value: `${stats.api_response_time || 0}ms`,
                  icon: '⚡',
                  status: stats.api_response_time > 1000 ? 'warning' : 'healthy'
                }
              ].map((card, index) => (
                <motion.div
                  key={index}
                  variants={itemVariants}
                  whileHover={{ scale: 1.02 }}
                  className={`${getStatusBackground(card.status)} border rounded-xl p-6 transition-all duration-300`}
                >
                  <div className="flex items-start justify-between mb-4">
                    <div className="text-4xl">{card.icon}</div>
                    <div className={`w-3 h-3 rounded-full ${getStatusColor(card.status).replace('text', 'bg')} animate-pulse`} />
                  </div>
                  <div className="text-[#f5f0e6]/60 text-sm mb-1">{card.title}</div>
                  <div className="text-2xl font-bold text-[#f5f0e6] font-['Playfair_Display']">
                    {typeof card.value === 'number' ? card.value.toLocaleString() : card.value}
                  </div>
                </motion.div>
              ))}
            </div>

            {/* Data Sources Status */}
            <motion.div variants={itemVariants} className="bg-[#0a1628]/80 backdrop-blur-sm border border-[#c9a959]/20 rounded-2xl p-6">
              <h2 className="text-2xl font-bold text-[#f5f0e6] mb-6 font-['Playfair_Display']">
                数据源状态
              </h2>
              <div className="space-y-4">
                {[
                  {
                    name: '本地文件',
                    status: stats.data_sources?.local_files?.enabled ? 'enabled' : 'disabled',
                    count: stats.data_sources?.local_files?.count || 0,
                    last_sync: stats.data_sources?.local_files?.last_sync || 'never'
                  },
                  {
                    name: '有道云笔记',
                    status: stats.data_sources?.youdao?.enabled ? 'enabled' : 'disabled',
                    count: stats.data_sources?.youdao?.count || 0,
                    last_sync: stats.data_sources?.youdao?.last_sync || 'never'
                  },
                  {
                    name: '手动上传',
                    status: 'enabled',
                    count: stats.data_sources?.manual?.count || 0,
                    last_sync: 'continuous'
                  }
                ].map((source, index) => (
                  <div
                    key={index}
                    className="flex items-center justify-between p-4 bg-[#0a1628] border border-[#c9a959]/10 rounded-lg"
                  >
                    <div className="flex items-center gap-4">
                      <div className={`w-2 h-2 rounded-full ${
                        source.status === 'enabled' ? 'bg-green-400' : 'bg-gray-400'
                      }`} />
                      <div>
                        <div className="text-[#f5f0e6] font-medium">{source.name}</div>
                        <div className="text-[#f5f0e6]/60 text-sm">
                          文档数量: {source.count.toLocaleString()} | 最后同步: {source.last_sync}
                        </div>
                      </div>
                    </div>
                    <div className={`px-3 py-1 rounded-full text-xs font-medium ${
                      source.status === 'enabled'
                        ? 'bg-green-900/20 text-green-400 border border-green-500/30'
                        : 'bg-gray-900/20 text-gray-400 border border-gray-500/30'
                    }`}>
                      {source.status === 'enabled' ? '启用' : '禁用'}
                    </div>
                  </div>
                ))}
              </div>
            </motion.div>

            {/* Performance Metrics */}
            <motion.div variants={itemVariants} className="bg-[#0a1628]/80 backdrop-blur-sm border border-[#c9a959]/20 rounded-2xl p-6">
              <h2 className="text-2xl font-bold text-[#f5f0e6] mb-6 font-['Playfair_Display']">
                性能指标
              </h2>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {[
                  {
                    label: '搜索平均响应时间',
                    value: `${stats.performance?.avg_search_time || 0}ms`,
                    threshold: 500,
                    unit: 'ms'
                  },
                  {
                    label: '文章生成平均时间',
                    value: `${stats.performance?.avg_generation_time || 0}s`,
                    threshold: 30,
                    unit: 's'
                  },
                  {
                    label: '文档上传成功率',
                    value: `${stats.performance?.upload_success_rate || 0}%`,
                    threshold: 95,
                    unit: '%'
                  },
                  {
                    label: '系统可用性',
                    value: `${stats.performance?.availability || 0}%`,
                    threshold: 99,
                    unit: '%'
                  },
                  {
                    label: '并发请求数',
                    value: stats.performance?.concurrent_requests || 0,
                    threshold: 100,
                    unit: ''
                  },
                  {
                    label: '内存使用率',
                    value: `${stats.performance?.memory_usage || 0}%`,
                    threshold: 80,
                    unit: '%'
                  }
                ].map((metric, index) => {
                  const numericValue = parseFloat(metric.value) || 0;
                  const isWarning = numericValue > metric.threshold;
                  const percentage = Math.min((numericValue / metric.threshold) * 100, 100);

                  return (
                    <div key={index} className="space-y-2">
                      <div className="flex justify-between items-center">
                        <span className="text-[#f5f0e6]/70 text-sm">{metric.label}</span>
                        <span className={`text-[#f5f0e6] font-semibold ${isWarning ? 'text-yellow-400' : ''}`}>
                          {metric.value}
                        </span>
                      </div>
                      <div className="h-2 bg-[#0a1628] rounded-full overflow-hidden">
                        <motion.div
                          initial={{ width: 0 }}
                          animate={{ width: `${percentage}%` }}
                          transition={{ duration: 1, delay: index * 0.1 }}
                          className={`h-full ${isWarning ? 'bg-yellow-400' : 'bg-[#c9a959]'}`}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            </motion.div>

            {/* Recent Activity */}
            <motion.div variants={itemVariants} className="bg-[#0a1628]/80 backdrop-blur-sm border border-[#c9a959]/20 rounded-2xl p-6">
              <h2 className="text-2xl font-bold text-[#f5f0e6] mb-6 font-['Playfair_Display']">
                最近活动
              </h2>
              <div className="space-y-4">
                {(stats.recent_activity || []).map((activity, index) => (
                  <div
                    key={index}
                    className="flex items-start gap-4 p-4 bg-[#0a1628] border border-[#c9a959]/10 rounded-lg"
                  >
                    <div className="text-2xl">
                      {activity.type === 'upload' ? '📤' :
                       activity.type === 'search' ? '🔍' :
                       activity.type === 'generation' ? '✍️' : '⚙️'}
                    </div>
                    <div className="flex-1">
                      <div className="text-[#f5f0e6] font-medium mb-1">{activity.description}</div>
                      <div className="text-[#f5f0e6]/60 text-sm">
                        {new Date(activity.timestamp).toLocaleString()}
                      </div>
                    </div>
                    <div className={`px-3 py-1 rounded-full text-xs font-medium ${
                      activity.status === 'success'
                        ? 'bg-green-900/20 text-green-400 border border-green-500/30'
                        : activity.status === 'error'
                        ? 'bg-red-900/20 text-red-400 border border-red-500/30'
                        : 'bg-yellow-900/20 text-yellow-400 border border-yellow-500/30'
                    }`}>
                      {activity.status}
                    </div>
                  </div>
                ))}
              </div>
            </motion.div>
          </motion.div>
        )}
      </div>
    </div>
  );
};

export default Dashboard;
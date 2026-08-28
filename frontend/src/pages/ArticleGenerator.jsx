import React, { useState } from 'react';
import { motion } from 'framer-motion';
import apiService from '../services/api';

const articleTypes = [
  { value: 'article', label: '公众号文章', icon: '✍️' },
  { value: 'blog', label: '博客文章', icon: '📝' },
  { value: 'tutorial', label: '教程指南', icon: '📚' },
  { value: 'technical', label: '技术文章', icon: '🧰' },
];

const ArticleGenerator = () => {
  const [formData, setFormData] = useState({
    topic: '',
    article_type: 'article',
    requirements: '',
    use_knowledge: true,
  });
  const [result, setResult] = useState(null);
  const [revisionInstruction, setRevisionInstruction] = useState('');
  const [isGenerating, setIsGenerating] = useState(false);
  const [isRevising, setIsRevising] = useState(false);
  const [error, setError] = useState('');

  const handleChange = (event) => {
    const { name, value, type, checked } = event.target;
    setFormData((current) => ({
      ...current,
      [name]: type === 'checkbox' ? checked : value,
    }));
  };

  const handleGenerate = async (event) => {
    event.preventDefault();
    setIsGenerating(true);
    setError('');
    try {
      setResult(await apiService.articles.generate(formData));
    } catch (requestError) {
      setError(requestError.message || '文章生成失败，请稍后重试');
    } finally {
      setIsGenerating(false);
    }
  };

  const handleRevise = async () => {
    if (!revisionInstruction.trim() || !result?.article) return;
    setIsRevising(true);
    setError('');
    try {
      const revised = await apiService.articles.revise({
        content: result.article,
        instruction: revisionInstruction,
        topic: formData.topic,
        use_knowledge: formData.use_knowledge,
        preserve_facts: true,
      });
      setResult((current) => ({
        ...current,
        article: revised.article,
        sources: revised.sources?.length ? revised.sources : current.sources,
        warnings: revised.warnings,
      }));
      setRevisionInstruction('');
    } catch (requestError) {
      setError(requestError.message || '文章修改失败，请稍后重试');
    } finally {
      setIsRevising(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#0a1628] py-16 px-4 sm:px-6 lg:px-8">
      <div className="max-w-6xl mx-auto">
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className="text-center mb-12"
        >
          <h1 className="text-4xl md:text-5xl font-bold text-[#f5f0e6] mb-4 font-['Playfair_Display']">
            基于你的资料写文章
          </h1>
          <p className="text-[#f5f0e6]/70 text-lg max-w-2xl mx-auto">
            从本地知识库检索依据，生成可追溯、可继续修改的文章初稿。
          </p>
        </motion.div>

        <div className="grid lg:grid-cols-2 gap-8 items-start">
          <form
            onSubmit={handleGenerate}
            className="bg-[#0a1628]/80 border border-[#c9a959]/20 rounded-2xl p-8 space-y-6"
          >
            <div>
              <label className="block text-[#f5f0e6] font-medium mb-2">
                文章主题 <span className="text-red-400">*</span>
              </label>
              <input
                name="topic"
                value={formData.topic}
                onChange={handleChange}
                placeholder="例如：个人知识库为什么比通用 AI 更适合写作"
                required
                className="w-full px-4 py-3 bg-[#0a1628] border border-[#c9a959]/30 rounded-lg text-[#f5f0e6] placeholder-[#f5f0e6]/40 focus:outline-none focus:border-[#c9a959]"
              />
            </div>

            <div>
              <label className="block text-[#f5f0e6] font-medium mb-3">文章类型</label>
              <div className="grid grid-cols-2 gap-3">
                {articleTypes.map((item) => (
                  <button
                    key={item.value}
                    type="button"
                    onClick={() => setFormData((current) => ({ ...current, article_type: item.value }))}
                    className={`p-3 rounded-lg border text-left transition-colors ${
                      formData.article_type === item.value
                        ? 'border-[#c9a959] bg-[#c9a959]/10 text-[#c9a959]'
                        : 'border-[#c9a959]/20 text-[#f5f0e6]/70'
                    }`}
                  >
                    <span className="mr-2">{item.icon}</span>{item.label}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="block text-[#f5f0e6] font-medium mb-2">写作要求</label>
              <textarea
                name="requirements"
                value={formData.requirements}
                onChange={handleChange}
                placeholder="目标读者、文章长度、语气、必须包含的观点……"
                rows={6}
                className="w-full px-4 py-3 bg-[#0a1628] border border-[#c9a959]/30 rounded-lg text-[#f5f0e6] placeholder-[#f5f0e6]/40 focus:outline-none focus:border-[#c9a959] resize-none"
              />
            </div>

            <label className="flex items-center gap-3 text-[#f5f0e6] cursor-pointer">
              <input
                type="checkbox"
                name="use_knowledge"
                checked={formData.use_knowledge}
                onChange={handleChange}
                className="w-4 h-4 accent-[#c9a959]"
              />
              使用本地知识库，并展示引用来源
            </label>

            <button
              disabled={isGenerating}
              className="w-full py-4 bg-gradient-to-r from-[#c9a959] to-[#f8d39c] text-[#0a1628] font-semibold rounded-lg disabled:opacity-50"
            >
              {isGenerating ? '正在检索资料并生成…' : '生成文章'}
            </button>
          </form>

          <div className="space-y-6">
            {error && (
              <div className="bg-red-900/20 border border-red-500/30 rounded-lg p-4 text-red-200">
                {error}
              </div>
            )}

            {!result && !isGenerating && (
              <div className="border border-dashed border-[#c9a959]/30 rounded-2xl p-10 text-center text-[#f5f0e6]/50">
                生成结果和本地资料来源会显示在这里。
              </div>
            )}

            {result && (
              <motion.div
                initial={{ opacity: 0, scale: 0.98 }}
                animate={{ opacity: 1, scale: 1 }}
                className="bg-[#0a1628]/80 border border-[#c9a959]/20 rounded-2xl p-8"
              >
                <div className="flex items-center justify-between mb-5">
                  <h2 className="text-2xl font-bold text-[#f5f0e6]">文章初稿</h2>
                  <button
                    onClick={() => navigator.clipboard.writeText(result.article || '')}
                    className="px-4 py-2 text-sm border border-[#c9a959]/30 text-[#c9a959] rounded-lg"
                  >
                    复制全文
                  </button>
                </div>

                <article className="text-[#f5f0e6]/85 whitespace-pre-wrap leading-7 max-h-[620px] overflow-y-auto pr-2">
                  {result.article}
                </article>

                {result.sources?.length > 0 && (
                  <div className="mt-8 pt-6 border-t border-[#c9a959]/15">
                    <h3 className="text-[#c9a959] font-semibold mb-3">本次参考资料</h3>
                    <div className="space-y-3">
                      {result.sources.map((source) => (
                        <div key={source.document_id} className="bg-[#c9a959]/5 rounded-lg p-3">
                          <div className="text-[#f5f0e6] text-sm font-medium">
                            {source.title}
                            <span className="text-[#f5f0e6]/40 ml-2">
                              相关度 {(source.score * 100).toFixed(0)}%
                            </span>
                          </div>
                          <p className="text-[#f5f0e6]/55 text-xs mt-1 line-clamp-2">
                            {source.excerpt}
                          </p>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {result.warnings?.map((warning) => (
                  <p key={warning} className="mt-3 text-xs text-amber-300/70">{warning}</p>
                ))}

                <div className="mt-8 pt-6 border-t border-[#c9a959]/15">
                  <label className="block text-[#f5f0e6] font-medium mb-2">继续修改</label>
                  <textarea
                    value={revisionInstruction}
                    onChange={(event) => setRevisionInstruction(event.target.value)}
                    placeholder="例如：开头更有冲突感，压缩第三部分，并保留所有数据。"
                    rows={3}
                    className="w-full px-4 py-3 bg-[#0a1628] border border-[#c9a959]/30 rounded-lg text-[#f5f0e6] placeholder-[#f5f0e6]/40 resize-none"
                  />
                  <button
                    type="button"
                    onClick={handleRevise}
                    disabled={isRevising || !revisionInstruction.trim()}
                    className="w-full mt-3 py-3 bg-[#c9a959]/10 border border-[#c9a959]/30 text-[#c9a959] rounded-lg disabled:opacity-40"
                  >
                    {isRevising ? '正在修改…' : '按要求修改文章'}
                  </button>
                </div>
              </motion.div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default ArticleGenerator;

import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Link } from 'react-router-dom';

const Hero = () => {
  const [typedText, setTypedText] = useState('');
  const [currentWordIndex, setCurrentWordIndex] = useState(0);
  const [isDeleting, setIsDeleting] = useState(false);

  const words = ['有依据的文章', '像你的表达', '可追溯的内容', '可修改的初稿'];

  useEffect(() => {
    const word = words[currentWordIndex];
    let timeout;

    if (isDeleting) {
      timeout = setTimeout(() => {
        setTypedText(word.substring(0, typedText.length - 1));
        if (typedText.length === 0) {
          setIsDeleting(false);
          setCurrentWordIndex((prev) => (prev + 1) % words.length);
        }
      }, 50);
    } else {
      timeout = setTimeout(() => {
        setTypedText(word.substring(0, typedText.length + 1));
        if (typedText.length === word.length) {
          setTimeout(() => setIsDeleting(true), 2000);
        }
      }, 100);
    }

    return () => clearTimeout(timeout);
  }, [typedText, currentWordIndex, isDeleting]);

  const containerVariants = {
    hidden: { opacity: 0 },
    visible: {
      opacity: 1,
      transition: {
        staggerChildren: 0.1,
        delayChildren: 0.2
      }
    }
  };

  const itemVariants = {
    hidden: { opacity: 0, y: 20 },
    visible: {
      opacity: 1,
      y: 0,
      transition: { duration: 0.6, ease: 'easeOut' }
    }
  };

  const floatVariants = {
    float: {
      y: [-10, 10, -10],
      transition: {
        duration: 6,
        repeat: Infinity,
        ease: 'easeInOut'
      }
    }
  };

  return (
    <div className="min-h-screen bg-[#0a1628] flex items-center justify-center relative overflow-hidden">
      {/* Background Effects */}
      <div className="absolute inset-0">
        <div className="absolute top-20 left-10 w-72 h-72 bg-[#c9a959]/5 rounded-full blur-3xl" />
        <div className="absolute bottom-20 right-10 w-96 h-96 bg-[#c9a959]/5 rounded-full blur-3xl" />
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[600px] bg-[#c9a959]/3 rounded-full blur-3xl" />
      </div>

      {/* Content */}
      <motion.div
        initial="hidden"
        animate="visible"
        variants={containerVariants}
        className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-20"
      >
        <div className="text-center">
          {/* Badge */}
          <motion.div variants={itemVariants} className="mb-8">
            <div className="inline-flex items-center px-4 py-2 rounded-full bg-[#c9a959]/10 border border-[#c9a959]/20">
              <span className="w-2 h-2 bg-[#c9a959] rounded-full mr-2 animate-pulse" />
              <span className="text-[#c9a959] text-sm font-medium">
                本地知识驱动的写作助手
              </span>
            </div>
          </motion.div>

          {/* Main Heading */}
          <motion.h1
            variants={itemVariants}
            className="text-5xl md:text-7xl font-bold text-[#f5f0e6] mb-6 font-['Playfair_Display'] leading-tight"
          >
            重新定义{' '}
            <span className="text-transparent bg-clip-text bg-gradient-to-r from-[#c9a959] to-[#f8d39c]">
              {typedText}
            </span>
            <span className="animate-pulse">|</span>
          </motion.h1>

          {/* Subtitle */}
          <motion.p
            variants={itemVariants}
            className="text-xl text-[#f5f0e6]/70 mb-12 max-w-3xl mx-auto"
          >
            从你的本地资料中检索依据，生成带来源、可继续修改的文章。
            资料留在自己的工作环境，表达更可信，也更接近你的积累。
          </motion.p>

          {/* CTA Buttons */}
          <motion.div
            variants={itemVariants}
            className="flex flex-col sm:flex-row gap-4 justify-center items-center mb-16"
          >
            <Link
              to="/generate"
              className="group relative px-8 py-4 bg-gradient-to-r from-[#c9a959] to-[#f8d39c] text-[#0a1628] font-semibold rounded-lg overflow-hidden"
            >
              <div className="absolute inset-0 bg-gradient-to-r from-[#f8d39c] to-[#c9a959] opacity-0 group-hover:opacity-100 transition-opacity duration-300" />
              <span className="relative flex items-center">
                开始创作
                <svg className="w-5 h-5 ml-2 group-hover:translate-x-1 transition-transform" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 8l4 4m0 0l-4 4m4-4H3" />
                </svg>
              </span>
            </Link>

            <Link
              to="/documents"
              className="px-8 py-4 border-2 border-[#c9a959]/30 text-[#f5f0e6] font-semibold rounded-lg hover:bg-[#c9a959]/10 transition-colors duration-300"
            >
              管理本地资料
            </Link>
          </motion.div>

          {/* Stats */}
          <motion.div
            variants={itemVariants}
            className="grid grid-cols-1 md:grid-cols-3 gap-8 max-w-4xl mx-auto"
          >
            {[
              { label: '资料来源', value: '本地知识', icon: '📚' },
              { label: '生成依据', value: '清晰可查', icon: '🔎' },
              { label: '文章结果', value: '持续可改', icon: '✍️' }
            ].map((stat, index) => (
              <motion.div
                key={index}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.8 + index * 0.1 }}
                whileHover={{ scale: 1.05 }}
                className="relative"
              >
                <div className="absolute inset-0 bg-gradient-to-br from-[#c9a959]/10 to-[#f8d39c]/10 rounded-xl blur-xl" />
                <div className="relative bg-[#0a1628]/80 backdrop-blur-sm border border-[#c9a959]/20 rounded-xl p-6">
                  <div className="text-3xl mb-2">{stat.icon}</div>
                  <div className="text-3xl font-bold text-[#c9a959] mb-1 font-['Playfair_Display']">
                    {stat.value}
                  </div>
                  <div className="text-[#f5f0e6]/60 text-sm">{stat.label}</div>
                </div>
              </motion.div>
            ))}
          </motion.div>

          {/* Feature Highlights */}
          <motion.div
            variants={itemVariants}
            className="mt-20 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6"
          >
            {[
              {
                title: '本地知识',
                description: '扫描自己的文档和笔记',
                icon: '📚'
              },
              {
                title: '来源追溯',
                description: '展示文章参考了哪些资料',
                icon: '🔍'
              },
              {
                title: '生成初稿',
                description: '自动组织大纲并完成文章',
                icon: '✍️'
              },
              {
                title: '持续修改',
                description: '按反馈重写并尽量保留事实',
                icon: '🛠️'
              }
            ].map((feature, index) => (
              <motion.div
                key={index}
                variants={floatVariants}
                animate="float"
                transition={{ delay: index * 0.2 }}
                whileHover={{ scale: 1.1 }}
                className="bg-[#0a1628]/60 backdrop-blur-sm border border-[#c9a959]/10 rounded-xl p-6 hover:border-[#c9a959]/30 transition-all duration-300"
              >
                <div className="text-3xl mb-3">{feature.icon}</div>
                <h3 className="text-[#f5f0e6] font-semibold mb-2 font-['Playfair_Display']">
                  {feature.title}
                </h3>
                <p className="text-[#f5f0e6]/60 text-sm">{feature.description}</p>
              </motion.div>
            ))}
          </motion.div>
        </div>
      </motion.div>
    </div>
  );
};

export default Hero;

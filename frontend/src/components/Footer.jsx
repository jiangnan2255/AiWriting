import React from 'react';
import { motion } from 'framer-motion';

const Footer = () => {
  const currentYear = new Date().getFullYear();

  return (
    <footer className="bg-[#0a1628] border-t border-[#c9a959]/10">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-8">
          {/* Brand Section */}
          <div className="md:col-span-2">
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
            >
              <div className="flex items-center space-x-2 mb-4">
                <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-[#c9a959] to-[#f8d39c] flex items-center justify-center">
                  <svg
                    className="w-6 h-6 text-[#0a1628]"
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"
                    />
                  </svg>
                </div>
                <span className="text-xl font-bold text-[#f5f0e6] font-['Playfair_Display']">
                  本知写作
                </span>
              </div>
              <p className="text-[#f5f0e6]/70 text-sm leading-relaxed mb-6">
                基于本地知识库生成有来源、可修改的文章，让自己的资料真正参与创作。
              </p>
              <div className="flex space-x-4">
                {[
                  { icon: '📚', label: '本地资料' },
                  { icon: '🔍', label: '来源可查' },
                  { icon: '✍️', label: '持续修改' }
                ].map((feature, index) => (
                  <div
                    key={index}
                    className="flex items-center space-x-2 text-[#c9a959]/80 text-xs"
                  >
                    <span>{feature.icon}</span>
                    <span>{feature.label}</span>
                  </div>
                ))}
              </div>
            </motion.div>
          </div>

          {/* Quick Links */}
          <div>
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ delay: 0.1 }}
            >
              <h3 className="text-[#f5f0e6] font-semibold mb-4 font-['Playfair_Display']">
                快速链接
              </h3>
              <ul className="space-y-3">
                {[
                  { name: '开始写作', path: '/generate' },
                  { name: '本地知识库', path: '/documents' }
                ].map((link, index) => (
                  <li key={index}>
                    <a
                      href={link.path}
                      className="text-[#f5f0e6]/70 text-sm hover:text-[#c9a959] transition-colors duration-300"
                    >
                      {link.name}
                    </a>
                  </li>
                ))}
              </ul>
            </motion.div>
          </div>

          {/* Resources */}
          <div>
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ delay: 0.2 }}
            >
              <h3 className="text-[#f5f0e6] font-semibold mb-4 font-['Playfair_Display']">
                技术支持
              </h3>
              <ul className="space-y-3">
                {[
                  { name: 'API 文档', url: 'http://localhost:8000/docs' },
                  { name: '部署指南', url: '#deploy' },
                  { name: '问题反馈', url: '#feedback' },
                  { name: '联系我们', url: '#contact' }
                ].map((resource, index) => (
                  <li key={index}>
                    <a
                      href={resource.url}
                      className="text-[#f5f0e6]/70 text-sm hover:text-[#c9a959] transition-colors duration-300"
                    >
                      {resource.name}
                    </a>
                  </li>
                ))}
              </ul>
            </motion.div>
          </div>
        </div>

        {/* Bottom Bar */}
        <motion.div
          initial={{ opacity: 0 }}
          whileInView={{ opacity: 1 }}
          viewport={{ once: true }}
          transition={{ delay: 0.3 }}
          className="mt-12 pt-8 border-t border-[#c9a959]/10 flex flex-col md:flex-row justify-between items-center"
        >
          <p className="text-[#f5f0e6]/60 text-sm">
            © {currentYear} 本知写作.
          </p>
          <div className="flex space-x-6 mt-4 md:mt-0">
            <a
              href="#privacy"
              className="text-[#f5f0e6]/60 text-sm hover:text-[#c9a959] transition-colors duration-300"
            >
              隐私政策
            </a>
            <a
              href="#terms"
              className="text-[#f5f0e6]/60 text-sm hover:text-[#c9a959] transition-colors duration-300"
            >
              服务条款
            </a>
          </div>
        </motion.div>
      </div>
    </footer>
  );
};

export default Footer;

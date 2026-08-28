"""
配置管理模块
支持从配置文件和环境变量加载配置
"""
import os
import logging
from typing import Dict, Any
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

logger = logging.getLogger(__name__)


def load_config(config_path: str = "config.yaml") -> Dict[str, Any]:
    """
    加载配置文件

    Args:
        config_path: 配置文件路径

    Returns:
        配置字典
    """
    try:
        import yaml

        if os.path.exists(config_path):
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            logger.info(f"配置加载成功: {config_path}")
            return config
        else:
            logger.warning(f"配置文件不存在: {config_path}，使用默认配置")
            return get_default_config()

    except ImportError:
        logger.warning("PyYAML 未安装，使用默认配置")
        return get_default_config()
    except Exception as e:
        logger.error(f"加载配置失败: {e}，使用默认配置")
        return get_default_config()


def get_default_config() -> Dict[str, Any]:
    """获取默认配置"""
    return {
        'app': {
            'name': '文章写作助手',
            'version': '1.0.0',
            'description': 'AI-powered article writing assistant'
        },
        'api': {
            'host': '0.0.0.0',
            'port': 8000,
            'debug': True,
            'cors_origins': ['*']
        },
        'vector_store': {
            'url': os.getenv('QDRANT_URL', 'http://localhost:6333'),
            'collection_name': os.getenv('QDRANT_COLLECTION', 'article_assistant'),
            'vector_size': 1024,
            'distance': 'COSINE'
        },
        'embeddings': {
            'model_name': os.getenv('EMBEDDING_MODEL', 'BAAI/bge-m3'),
            'use_fp16': os.getenv('USE_FP16', 'False').lower() == 'true',
            'device': os.getenv('EMBEDDING_DEVICE', 'auto'),
            'batch_size': int(os.getenv('EMBEDDING_BATCH_SIZE', '32')),
            'max_length': int(os.getenv('EMBEDDING_MAX_LENGTH', '512'))
        },
        'llm': {
            'model': os.getenv('LLM_MODEL', 'deepseek-chat'),
            'temperature': float(os.getenv('LLM_TEMPERATURE', '0.7')),
            'max_tokens': int(os.getenv('LLM_MAX_TOKENS', '2000')),
            'api_key': os.getenv('LLM_API_KEY', '')
        },
        'workflow': {
            'max_refinement_iterations': int(os.getenv('MAX_REFINEMENT_ITERATIONS', '3')),
            'max_outline_sections': int(os.getenv('MAX_OUTLINE_SECTIONS', '10'))
        },
        'data_sources': {
            'local_files': {
                'enabled': True,
                'directory': os.getenv('LOCAL_FILES_DIR', './data/local_docs'),
                'supported_extensions': ['.md', '.txt', '.pdf', '.docx', '.pptx'],
                'recursive': True,
                'exclude_dirs': ['__pycache__', '.git', '.idea', 'node_modules', 'venv']
            },
            'youdao': {
                'enabled': os.getenv('YDAO_ENABLED', 'False').lower() == 'true',
                'export_path': os.getenv('YDAO_EXPORT_PATH', './data/youdao_notes'),
                'token': os.getenv('YDAO_TOKEN', '')
            }
        },
        'logging': {
            'level': os.getenv('LOG_LEVEL', 'INFO'),
            'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        }
    }


def get_config_section(section: str) -> Dict[str, Any]:
    """
    获取特定配置节

    Args:
        section: 配置节名称

    Returns:
        配置节字典
    """
    config = load_config()
    return config.get(section, {})


def update_config_section(section: str, updates: Dict[str, Any]) -> Dict[str, Any]:
    """
    更新配置节

    Args:
        section: 配置节名称
        updates: 更新的内容

    Returns:
        更新后的配置节
    """
    config = load_config()
    if section in config:
        config[section].update(updates)
    else:
        config[section] = updates
    return config[section]


def get_env_config() -> Dict[str, str]:
    """
    获取环境变量配置

    Returns:
        环境变量字典
    """
    return {
        'QDRANT_URL': os.getenv('QDRANT_URL', 'http://localhost:6333'),
        'QDRANT_COLLECTION': os.getenv('QDRANT_COLLECTION', 'article_assistant'),
        'EMBEDDING_MODEL': os.getenv('EMBEDDING_MODEL', 'BAAI/bge-m3'),
        'EMBEDDING_DEVICE': os.getenv('EMBEDDING_DEVICE', 'auto'),
        'LLM_MODEL': os.getenv('LLM_MODEL', 'deepseek-chat'),
        'LLM_API_KEY': os.getenv('LLM_API_KEY', ''),
        'LOG_LEVEL': os.getenv('LOG_LEVEL', 'INFO')
    }


# 便捷函数
def get_vector_store_config() -> Dict[str, Any]:
    """获取向量存储配置"""
    return get_config_section('vector_store')


def get_embeddings_config() -> Dict[str, Any]:
    """获取嵌入模型配置"""
    return get_config_section('embeddings')


def get_llm_config() -> Dict[str, Any]:
    """获取 LLM 配置"""
    return get_config_section('llm')


def get_data_sources_config() -> Dict[str, Any]:
    """获取数据源配置"""
    return get_config_section('data_sources')
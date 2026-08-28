"""
API 依赖注入模块
提供全局依赖函数
"""
from fastapi import Depends
from typing import Any
import logging

logger = logging.getLogger(__name__)

# 全局应用状态
_app_state = {
    'assistant': None,
    'config': None
}


def set_app_state(assistant=None, config=None):
    """设置全局应用状态"""
    if assistant:
        _app_state['assistant'] = assistant
    if config:
        _app_state['config'] = config


def get_assistant():
    """获取助手实例（依赖注入）"""
    assistant = _app_state.get('assistant')
    if not assistant:
        raise RuntimeError("助手未初始化，请检查服务启动状态")
    return assistant


def get_config():
    """获取配置（依赖注入）"""
    return _app_state.get('config')
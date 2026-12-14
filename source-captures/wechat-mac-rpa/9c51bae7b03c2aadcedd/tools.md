# wechat-mac-rpa — Toolset source

Complete copies of the selected upstream source files, including prompt templates and tool registration code. These are source archives, not assembled system messages or captured API tool schemas. No CLI or model request was executed.

Source tool declarations and registration code; enabled runtime tool schemas are not inferred.

## src/tools/builtin_tools.py

Source: https://github.com/wq19901103wq/wechat-mac-rpa/blob/e05b735ea89bb6800f9fa1360b116373949896ea/src/tools/builtin_tools.py

SHA-256: `beadabedac96919ffa6a5bc58582c69c417e618589c16144254bd9c4553a979f`

```
"""内置工具 - 时间、天气、搜索"""


from datetime import datetime
from pathlib import Path
import sys

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "third_party/digital-human"))
from digital_human.tools import web as _web_tools

from .print_3d_tools import register_print3d_tools
from .stock_tools import stock_query
from .tool_registry import get_registry
from .tuya_tools import register_tuya_tools


_DIRECT_PROXIES = {"http": "", "https": ""}


def _get_current_time() -> str:
    """获取当前时间"""
    now = datetime.now()
    return now.strftime("%Y年%m月%d日 %H:%M:%S %A")


def _get_weather(city: str = "", date: str = "今天") -> str:
    """获取指定城市的天气"""
    if not city:
        return "请提供城市名称"
    try:
        # 使用 wttr.in 免费天气 API
        url = f"https://wttr.in/{city}?format=j1&lang=zh"
        resp = requests.get(url, timeout=10, proxies=_DIRECT_PROXIES)
        data = resp.json()
        current = data["current_condition"][0]
        temp = current["temp_C"]
        desc = current["lang_zh"][0]["value"] if "lang_zh" in current else current["weatherDesc"][0]["value"]
        humidity = current["humidity"]
        wind = current["windspeedKmph"]
        return f"{city} {date}：{desc}，{temp}℃，湿度{humidity}%，风速{wind}km/h"
    except Exception as e:
        return f"获取{city}天气失败: {e}"


def _web_search(query: str = "", *, structured=False, fetch=None):
    return _web_tools.web_search(query, structured=structured, fetch=fetch or requests.get)


def _browse_url(url: str = "", *, structured=False, fetch=None):
    return _web_tools.browse_url(url, structured=structured, fetch=fetch or requests.get)


def _search_in_page(url: str = "", keyword: str = "") -> str:
    return _web_tools.search_in_page(url, keyword)


def register_builtin_tools(registry=None):
    """注册所有内置工具"""
    if registry is None:
        registry = get_registry()

    registry.register(
        name="get_current_time",
        description="获取当前日期和时间",
        parameters={
            "type": "object",
            "properties": {},
        },
        func=_get_current_time,
    )

    registry.register(
        name="get_weather",
        description="获取指定城市的天气信息。日期可选，默认为今天。",
        parameters={
            "type": "object",
            "properties": {
                "city": {
                    "type": "string",
                    "description": "城市名称，如'上海'、'北京'、'东京'",
                },
                "date": {
                    "type": "string",
                    "description": "日期，如'今天'、'明天'、'后天'，默认为今天",
                },
            },
            "required": ["city"],
        },
        func=_get_weather,
    )


    functions = dict(web_search=_web_search, browse_url=_browse_url, search_in_page=_search_in_page)
    for schema in _web_tools.WEB_SCHEMAS:
        definition = schema['function']
        registry.register(**definition, func=functions[definition['name']])

    registry.register(
        name="stock_query",
        description="查询股票实时行情。支持A股（sh600519/sz000001）、港股（hk00700）、美股（AAPL）。多个代码用逗号分隔。",
        parameters={
            "type": "object",
            "properties": {
                "stock_code": {
                    "type": "string",
                    "description": "股票代码，如 sh600519、sz000001、hk00700、AAPL。多个用逗号分隔。",
                },
            },
            "required": ["stock_code"],
        },
        func=stock_query,
    )

    # 注册 Tuya 智能家居工具
    register_tuya_tools(registry)

    # 注册 3D 打印工具
    register_print3d_tools(registry)

```

## src/tools/tool_registry.py

Source: https://github.com/wq19901103wq/wechat-mac-rpa/blob/e05b735ea89bb6800f9fa1360b116373949896ea/src/tools/tool_registry.py

SHA-256: `77b509114a6be4acf7c4005829641526c0a0771e825bffacefc25015880dbb93`

```
"""工具注册表 - 管理所有可用工具"""

import json
import logging
import threading
from typing import Any, Callable, Dict, List

_logger = logging.getLogger("src.tool_registry")


class Tool:
    """单个工具定义"""

    def __init__(
        self,
        name: str,
        description: str,
        parameters: Dict[str, Any],
        func: Callable,
    ):
        self.name = name
        self.description = description
        self.parameters = parameters
        self.func = func

    def to_openai_schema(self) -> Dict:
        """转换为 OpenAI function calling schema"""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }

    def execute(self, arguments: str) -> str:
        """执行工具，返回文本结果"""
        try:
            args = json.loads(arguments) if arguments else {}
            result = self.func(**args)
            return str(result) if result is not None else ""
        except (json.JSONDecodeError, TypeError, ValueError) as e:
            _logger.warning("工具 %s 参数解析/执行失败: %s", self.name, e)
            return f"工具执行出错: {e}"
        except Exception as e:
            _logger.warning("工具 %s 执行异常: %s", self.name, e, exc_info=True)
            return f"工具执行出错: {e}"


class ToolRegistry:
    """工具注册表"""

    def __init__(self):
        self._tools: Dict[str, Tool] = {}

    def register(
        self,
        name: str,
        description: str,
        parameters: Dict[str, Any],
        func: Callable,
    ) -> Tool:
        """注册一个新工具"""
        tool = Tool(name, description, parameters, func)
        self._tools[name] = tool
        return tool

    def get(self, name: str) -> Tool:
        return self._tools[name]

    def has(self, name: str) -> bool:
        return name in self._tools

    def list_tools(self) -> List[Tool]:
        return list(self._tools.values())

    def to_openai_schemas(self) -> List[Dict]:
        """获取所有工具的 OpenAI schema"""
        return [t.to_openai_schema() for t in self._tools.values()]


# 全局单例（受 Lock 保护的双重检查锁定，见 AGENTS.md 3.6）
_registry: "ToolRegistry | None" = None
_registry_lock = threading.Lock()


def get_registry() -> ToolRegistry:
    global _registry
    if _registry is None:
        with _registry_lock:
            if _registry is None:
                _registry = ToolRegistry()
    return _registry

```

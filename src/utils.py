"""
SEU 抢课脚本 - 公共工具模块

提供通用的 HTTP 请求重试工具、JSON 响应解析器工厂、
以及登录凭证获取函数，用于消除各模块中重复的 try-except 模板代码。

用法示例:
    from src.utils import _request_with_retry, json_response_parser, get_credentials

    # 带重试的 GET 请求
    data = _request_with_retry(
        session=session,
        method="GET",
        url="https://api.example.com/courses",
        params={"page": 1, "size": 20},
        parse_response=json_response_parser(data_key="data"),
        action_desc="获取课程列表",
    )

    # 带重试的 POST 请求
    result = _request_with_retry(
        session=session,
        method="POST",
        url="https://api.example.com/select",
        json_data={"courseId": "12345"},
        parse_response=json_response_parser(expected_fields=["success", "message"]),
        action_desc="选课",
    )
"""

import logging
import os
import time
from getpass import getpass
from typing import Any, Callable, Optional, Tuple

import requests
from requests import Response, Session

logger = logging.getLogger(__name__)


def _request_with_retry(
    session: Session,
    method: str,
    url: str,
    *,
    params: Optional[dict] = None,
    json_data: Optional[dict] = None,
    headers: Optional[dict] = None,
    timeout: int = 10,
    max_retries: int = 3,
    retry_interval: float = 1.0,
    parse_response: Optional[Callable[[Response], Any]] = None,
    default_return: Any = None,
    action_desc: str = "请求",
) -> Any:
    """
    带重试机制的 HTTP 请求工具函数。

    封装了完整的重试循环和异常处理逻辑，支持 GET/POST 等 HTTP 方法。
    可传入自定义的响应解析函数，灵活处理不同接口的返回格式。
    对 4xx 客户端错误直接返回默认值，不进行重试。

    Args:
        session: requests.Session 实例，用于维持 HTTP 会话
        method: HTTP 方法（'GET', 'POST', 'PUT', 'DELETE' 等）
        url: 请求 URL
        params: URL 查询参数字典
        json_data: JSON 格式的请求体字典
        headers: 自定义请求头字典
        timeout: 请求超时时间（秒），默认 10 秒
        max_retries: 最大重试次数，默认 3 次
        retry_interval: 重试间隔（秒），默认 1 秒
        parse_response: 响应解析函数，接收 Response 对象，返回解析后的数据。
                        如果返回 None 表示解析失败，会触发重试。
                        如果为 None，则直接返回 Response 对象。
        default_return: 所有重试均失败后的默认返回值，默认 None
        action_desc: 操作描述文本，用于日志输出，便于识别请求来源

    Returns:
        解析后的响应数据（由 parse_response 决定类型），
        或原始 Response 对象（当 parse_response 为 None 时），
        或 default_return（所有重试均失败时）

    Example:
        >>> data = _request_with_retry(
        ...     session=session,
        ...     method="GET",
        ...     url="https://api.example.com/courses",
        ...     params={"page": 1},
        ...     parse_response=json_response_parser(data_key="data"),
        ...     action_desc="查询课程列表",
        ... )
    """
    last_error: Optional[str] = None

    for attempt in range(1, max_retries + 1):
        try:
            logger.info(f"{action_desc}（第 {attempt}/{max_retries} 次尝试）")

            response = session.request(
                method=method.upper(),
                url=url,
                params=params,
                json=json_data,
                headers=headers,
                timeout=timeout,
            )
            response.raise_for_status()

            # 如果提供了解析函数，使用它处理响应
            if parse_response is not None:
                result = parse_response(response)
                if result is not None:
                    return result
                # 解析返回 None，视为空结果，触发重试
                logger.warning(f"{action_desc} 返回空结果，准备重试...")
            else:
                # 没有解析函数，直接返回 Response 对象
                return response

        except requests.exceptions.Timeout:
            last_error = f"请求超时（{timeout}秒）"
            logger.warning(f"{action_desc} 超时: {last_error}")
        except requests.exceptions.ConnectionError as e:
            last_error = f"连接错误: {e}"
            logger.warning(f"{action_desc} 连接失败: {last_error}")
        except requests.exceptions.HTTPError as e:
            status_code = e.response.status_code if e.response is not None else "N/A"
            last_error = f"HTTP {status_code}: {e}"
            logger.warning(f"{action_desc} HTTP 错误: {last_error}")

            # 4xx 客户端错误不重试（如 400 参数错误、401 未授权、404 不存在等）
            if e.response is not None and 400 <= e.response.status_code < 500:
                logger.error(f"{action_desc} 客户端错误（{status_code}），停止重试")
                return default_return
        except Exception as e:
            last_error = f"未知错误: {e}"
            logger.exception(f"{action_desc} 未知异常")

        # 重试前等待（最后一次失败后不需要等待）
        if attempt < max_retries:
            time.sleep(retry_interval)

    logger.error(f"{action_desc} 所有 {max_retries} 次重试均失败: {last_error}")
    return default_return


def json_response_parser(
    data_key: Optional[str] = None,
    expected_fields: Optional[list] = None,
) -> Callable[[Response], Optional[dict]]:
    """
    创建 JSON 响应解析器的工厂函数。

    生成一个用于解析 JSON 格式 HTTP 响应的函数，支持从嵌套字段提取数据，
    以及检查响应中是否包含必需的字段。

    Args:
        data_key: 如果指定，从 response.json()[data_key] 提取数据。
                  例如，对于 {"code": 200, "data": [...]}，传入 data_key="data"
                  将返回 [...] 部分。
        expected_fields: 如果指定，检查 JSON 响应中是否包含这些字段。
                         缺少任一字段时返回 None。

    Returns:
        解析函数，接收 Response 对象，返回解析后的字典或 None

    Example:
        >>> parser = json_response_parser(data_key="data", expected_fields=["code"])
        >>> result = parser(response)
        >>> # 如果 response.json() 为 {"code": 200, "data": {"id": 1}}
        >>> # 则 result 为 {"id": 1}
    """
    if expected_fields is not None and not isinstance(expected_fields, list):
        raise TypeError("expected_fields 必须是列表或 None")

    def parser(response: Response) -> Optional[dict]:
        """解析 JSON 响应。"""
        try:
            data = response.json()
        except ValueError:
            logger.error(f"响应不是有效的 JSON: {response.text[:200]}")
            return None

        # 检查必需字段
        if expected_fields:
            for field in expected_fields:
                if field not in data:
                    logger.warning(f"响应中缺少字段 '{field}'")
                    return None

        # 提取嵌套数据
        if data_key:
            return data.get(data_key)

        return data

    return parser


def get_credentials(
    config: Optional[dict] = None,
    interactive: bool = False,
) -> Tuple[Optional[str], Optional[str]]:
    """
    获取登录凭证，优先级：环境变量 > config.json > 交互输入。

    按以下优先级依次尝试获取用户名和密码：
    1. 环境变量 SEU_USERNAME 和 SEU_PASSWORD（最高优先级）
    2. config.json 配置文件中的 username 和 password 字段
    3. 交互式输入（仅当 interactive=True 时）

    Args:
        config: 从 config.json 读取的配置字典（可选），应包含
                "username" 和 "password" 键
        interactive: 是否允许交互式输入。
                     为 True 时，如果环境变量和配置文件均未提供凭证，
                     会提示用户在终端输入。

    Returns:
        (username, password) 元组。
        如果成功获取凭证则返回 (str, str)，否则返回 (None, None)。

    Example:
        >>> # 仅从环境变量和配置文件获取
        >>> username, password = get_credentials(config=config_data)
        >>>
        >>> # 允许交互式输入
        >>> username, password = get_credentials(config=config_data, interactive=True)
    """
    username: Optional[str] = None
    password: Optional[str] = None

    # 1. 环境变量（最高优先级）
    username = os.environ.get("SEU_USERNAME")
    password = os.environ.get("SEU_PASSWORD")

    if username and password:
        logger.info("从环境变量读取登录凭证")
        return username, password

    # 2. config.json 配置文件
    if config:
        username = config.get("username")
        password = config.get("password")
        if username and password:
            logger.info("从配置文件读取登录凭证")
            return username, password

    # 3. 交互输入（最低优先级）
    if interactive:
        print("请输入登录凭证：")
        if not username:
            username = input("用户名: ").strip()
        if not password:
            password = getpass("密码: ")
        if username and password:
            return username, password

    logger.warning("无法获取登录凭证")
    return None, None


__all__ = ["_request_with_retry", "json_response_parser", "get_credentials"]

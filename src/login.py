"""
SEU 抢课脚本 - 登录模块

提供 SEULogin 类，负责选课系统的用户登录、登录状态验证、
Cookie 的获取、保存与加载等功能。
"""

import json
import logging
import time
from pathlib import Path
from typing import Any, Optional

import requests

from src import config
from src.utils import _request_with_retry, json_response_parser

# 创建模块级日志记录器
logger = logging.getLogger(__name__)


class SEULogin:
    """东南大学选课系统登录管理器

    负责处理用户登录、登录状态验证、Cookie 持久化等操作。

    Attributes:
        session: requests.Session 对象，用于维持会话
        base_url: 选课系统基础 URL
    """

    def __init__(
        self,
        session: requests.Session,
        base_url: str = config.BASE_URL,
        headers: Optional[dict] = None,
        timeout: int = config.TIMEOUT,
        max_retries: int = config.MAX_RETRIES,
        retry_interval: float = config.RETRY_INTERVAL,
        cookie_file: str = config.COOKIE_FILE_PATH,
        check_login_url: str = config.CHECK_LOGIN_URL,
    ):
        """初始化登录管理器

        Args:
            session: requests.Session 对象，用于维持 HTTP 会话
            base_url: 选课系统基础 URL，默认使用 config 中的配置
            headers: 自定义请求头，默认使用 config 中的配置
            timeout: 请求超时时间（秒），默认使用 config 中的配置
            max_retries: 最大重试次数，默认使用 config 中的配置
            retry_interval: 重试间隔（秒），默认使用 config 中的配置
            cookie_file: Cookie 文件保存路径，默认使用 config 中的配置
            check_login_url: 登录状态检查接口 URL，默认使用 config 中的配置
        """
        self.session = session
        self.base_url = base_url.rstrip("/")
        self.headers = headers or config.HEADERS
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_interval = retry_interval
        self.cookie_file = cookie_file
        self.check_login_url = check_login_url
        self._is_logged_in: bool = False

    def login(
        self,
        username: str,
        password: str,
        captcha: Optional[str] = None,
    ) -> bool:
        """执行登录操作

        向登录接口发送 POST 请求，携带用户名、密码和可选的验证码。
        使用 _request_with_retry() 简化请求重试逻辑。
        如果 requests 登录失败，自动尝试 Playwright 回退登录。

        Args:
            username: 学号
            password: 密码
            captcha: 验证码（如果有），默认为 None

        Returns:
            bool: 登录成功返回 True，失败返回 False
        """
        if not username or not password:
            raise ValueError("用户名和密码不能为空")

        url = f"{self.base_url}/login"
        json_data: dict[str, Any] = {
            "username": username,
            "password": password,
        }
        if captcha:
            json_data["captcha"] = captcha

        parser = json_response_parser(expected_fields=["code", "message"])
        result = _request_with_retry(
            session=self.session,
            method="POST",
            url=url,
            json_data=json_data,
            headers=self.headers,
            timeout=self.timeout,
            max_retries=self.max_retries,
            retry_interval=self.retry_interval,
            parse_response=parser,
            action_desc="用户登录",
            default_return={},
        )

        if self._parse_login_result(result):
            self.save_cookies()
            return True

        # 如果 requests 登录失败，尝试 Playwright 回退
        logger.info("requests 登录失败，尝试 Playwright 回退登录...")
        return self._login_with_playwright(username, password, captcha)

    def _parse_login_result(self, result: Optional[dict]) -> bool:
        """解析登录接口返回的结果

        根据实际接口返回的数据结构判断登录是否成功。

        Args:
            result: 登录接口返回的 JSON 数据（可能为 None）

        Returns:
            bool: 登录成功返回 True，失败返回 False
        """
        if not result:
            return False

        # 兼容多种成功响应格式
        if result.get("code") in (200, "200", 0, "0"):
            return True
        if result.get("success"):
            return True
        if result.get("token"):
            return True

        return False

    def check_login_status(self) -> bool:
        """检查当前会话的登录状态

        通过访问配置的登录状态检查接口来验证登录状态。

        Returns:
            bool: 已登录返回 True，未登录返回 False
        """
        parser = json_response_parser(expected_fields=["code"])
        result = _request_with_retry(
            session=self.session,
            method="GET",
            url=self.check_login_url,
            headers=self.headers,
            timeout=self.timeout,
            max_retries=1,  # 检查状态不需要多次重试
            retry_interval=self.retry_interval,
            parse_response=parser,
            action_desc="检查登录状态",
            default_return={},
        )

        if result and result.get("code") in (200, "200", 0, "0"):
            self._is_logged_in = True
            logger.info("当前会话已登录")
            return True

        self._is_logged_in = False
        logger.info("当前会话未登录或已过期")
        return False

    def _login_with_playwright(
        self,
        username: str,
        password: str,
        captcha: Optional[str] = None,
    ) -> bool:
        """
        使用 Playwright 进行登录（回退方案）
        适用于需要 JavaScript 渲染或滑块验证码的场景

        Args:
            username: 用户名
            password: 密码
            captcha: 验证码（可选）

        Returns:
            bool: 登录是否成功
        """
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            logger.error(
                "Playwright 未安装，请执行: pip install playwright && playwright install chromium"
            )
            return False

        login_url = f"{self.base_url}/login"

        try:
            with sync_playwright() as p:
                # 启动浏览器（可见模式，方便用户处理验证码）
                browser = p.chromium.launch(
                    headless=config.PLAYWRIGHT_HEADLESS,
                    timeout=config.PLAYWRIGHT_TIMEOUT,
                )
                context = browser.new_context(
                    viewport={"width": 1280, "height": 720},
                )
                page = context.new_page()

                # 导航到登录页
                logger.info(f"Playwright 正在导航到登录页: {login_url}")
                page.goto(login_url, timeout=config.PLAYWRIGHT_TIMEOUT)

                # 等待页面加载完成
                page.wait_for_load_state("networkidle")

                # 填写登录表单（选择器需根据实际页面调整）
                logger.info("正在填写登录表单...")

                # 尝试多种常见选择器
                username_selectors = [
                    "#username",
                    "input[name='username']",
                    "input[type='text']",
                    "input[id*='user']",
                    "input[placeholder*='用户']",
                    "input[placeholder*='账号']",
                ]
                password_selectors = [
                    "#password",
                    "input[name='password']",
                    "input[type='password']",
                    "input[id*='pass']",
                    "input[placeholder*='密码']",
                ]

                # 查找并填写用户名
                username_filled = False
                for selector in username_selectors:
                    try:
                        input_el = page.wait_for_selector(selector, timeout=3000)
                        if input_el:
                            input_el.fill(username)
                            username_filled = True
                            logger.info(f"已填写用户名（选择器: {selector}）")
                            break
                    except Exception:
                        continue

                # 查找并填写密码
                password_filled = False
                for selector in password_selectors:
                    try:
                        input_el = page.wait_for_selector(selector, timeout=3000)
                        if input_el:
                            input_el.fill(password)
                            password_filled = True
                            logger.info(f"已填写密码（选择器: {selector}）")
                            break
                    except Exception:
                        continue

                if not username_filled or not password_filled:
                    logger.error("未能找到登录表单输入框")
                    browser.close()
                    return False

                # 处理验证码（如果有）
                if captcha:
                    captcha_selectors = [
                        "#captcha",
                        "input[name='captcha']",
                        "input[placeholder*='验证码']",
                    ]
                    for selector in captcha_selectors:
                        try:
                            input_el = page.wait_for_selector(selector, timeout=3000)
                            if input_el:
                                input_el.fill(captcha)
                                logger.info("已填写验证码")
                                break
                        except Exception:
                            continue

                # 点击登录按钮
                login_button_selectors = [
                    "button[type='submit']",
                    "button:has-text('登录')",
                    "input[type='submit']",
                    "button:has-text('登 录')",
                    "#loginBtn",
                    ".login-btn",
                    ".submit-btn",
                ]

                login_clicked = False
                for selector in login_button_selectors:
                    try:
                        btn = page.wait_for_selector(selector, timeout=3000)
                        if btn:
                            btn.click()
                            login_clicked = True
                            logger.info(f"已点击登录按钮（选择器: {selector}）")
                            break
                    except Exception:
                        continue

                if not login_clicked:
                    logger.error("未能找到登录按钮")
                    browser.close()
                    return False

                # 等待登录完成
                page.wait_for_load_state(
                    "networkidle", timeout=config.PLAYWRIGHT_TIMEOUT
                )

                # 提取 Cookie 并注入 requests.Session
                cookies = context.cookies()
                for cookie in cookies:
                    self.session.cookies.set(
                        cookie["name"],
                        cookie["value"],
                        domain=cookie.get("domain", ""),
                        path=cookie.get("path", "/"),
                    )

                browser.close()

                # 验证登录状态
                if self.check_login_status():
                    logger.info("Playwright 登录成功")
                    self.save_cookies()
                    return True
                else:
                    logger.error("Playwright 登录后验证失败")
                    return False

        except Exception as e:
            logger.error(f"Playwright 登录失败: {e}")
            return False

    def get_cookies(self) -> dict[str, str]:
        """获取当前会话中的所有 Cookie

        Returns:
            dict: 包含所有 Cookie 键值对的字典
        """
        cookies = self.session.cookies.get_dict()
        logger.debug("获取到 %d 个 Cookie", len(cookies))
        return cookies

    def save_cookies(self, filepath: Optional[str] = None) -> bool:
        """将当前会话的 Cookie 保存到文件

        使用 JSON 格式保存，方便跨会话复用登录状态。

        Args:
            filepath: Cookie 文件保存路径，默认使用构造函数中指定的路径

        Returns:
            bool: 保存成功返回 True，失败返回 False
        """
        try:
            filepath = filepath or self.cookie_file
            cookies = self.get_cookies()
            if not cookies:
                logger.warning("没有 Cookie 可保存")
                return False

            # 确保目标目录存在
            file_path = Path(filepath)
            file_path.parent.mkdir(parents=True, exist_ok=True)

            # 将 Cookie 写入 JSON 文件
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(cookies, f, ensure_ascii=False, indent=2)

            logger.info("Cookie 已保存到：%s", filepath)
            return True

        except IOError as e:
            logger.error("保存 Cookie 时发生文件错误：%s", e)
            return False
        except Exception as e:
            logger.error("保存 Cookie 时发生未知错误：%s", e)
            return False

    def load_cookies(self, filepath: Optional[str] = None) -> bool:
        """从文件加载 Cookie 到当前会话

        从之前保存的 JSON 文件中读取 Cookie 并设置到当前 session 中。

        Args:
            filepath: Cookie 文件路径，默认使用构造函数中指定的路径

        Returns:
            bool: 加载成功返回 True，失败返回 False
        """
        try:
            filepath = filepath or self.cookie_file
            file_path = Path(filepath)
            if not file_path.exists():
                logger.warning("Cookie 文件不存在：%s", filepath)
                return False

            # 从 JSON 文件读取 Cookie
            with open(file_path, "r", encoding="utf-8") as f:
                cookies = json.load(f)

            if not cookies:
                logger.warning("Cookie 文件为空")
                return False

            # 将 Cookie 设置到 session 中
            for name, value in cookies.items():
                self.session.cookies.set(name, value)

            logger.info("已从 %s 加载 %d 个 Cookie", filepath, len(cookies))
            return True

        except json.JSONDecodeError:
            logger.error("Cookie 文件格式错误，不是有效的 JSON")
            return False
        except IOError as e:
            logger.error("加载 Cookie 时发生文件错误：%s", e)
            return False
        except Exception as e:
            logger.error("加载 Cookie 时发生未知错误：%s", e)
            return False

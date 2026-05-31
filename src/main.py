"""
SEU 抢课脚本 - 主入口

提供两种运行模式：
1. 交互式命令行模式：用户手动输入信息，逐步操作
2. 自动化抢课模式：从配置文件读取参数，自动完成登录、监控、选课

用法：
    python main.py --interactive              # 交互模式
    python main.py --auto --courses 12345,67890  # 自动抢课模式
    python main.py --config config.json        # 从配置文件读取
"""

import argparse
import json
import logging
import os
import sys
from typing import Any, Optional

import requests

from src import config
from src.course_query import SEUCourseQuery
from src.course_select import SEUCourseSelect
from src.login import SEULogin
from src.monitor import SEUCourseMonitor
from src.utils import get_credentials

logger = logging.getLogger(__name__)


def setup_logging(level: str = "INFO", log_file: Optional[str] = None) -> None:
    """配置日志系统

    Args:
        level: 日志级别，可选 DEBUG/INFO/WARNING/ERROR
        log_file: 日志文件路径，为 None 时仅输出到控制台
    """
    log_level = getattr(logging, level.upper(), logging.INFO)

    handlers = [logging.StreamHandler(sys.stdout)]
    if log_file:
        handlers.append(logging.FileHandler(log_file, encoding="utf-8"))

    logging.basicConfig(
        level=log_level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=handlers,
    )


def load_config(config_path: str = "config.json") -> dict[str, Any]:
    """加载配置文件

    Args:
        config_path: 配置文件路径

    Returns:
        dict: 配置字典，文件不存在或格式错误时返回空字典
    """
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        logger.warning(f"配置文件 {config_path} 不存在，使用默认配置")
        return {}
    except json.JSONDecodeError as e:
        logger.error(f"配置文件格式错误: {e}")
        return {}


def _handle_login(
    login: SEULogin,
    username: Optional[str] = None,
    password: Optional[str] = None,
) -> bool:
    """处理登录流程

    依次尝试：已保存的 Cookie → 传入的凭证 → 环境变量 → 交互输入。

    Args:
        login: SEULogin 实例
        username: 用户名（可选）
        password: 密码（可选）

    Returns:
        bool: 登录成功返回 True，否则返回 False
    """
    # 如果未提供凭证，尝试从环境变量获取
    if not username or not password:
        cred_username, cred_password = get_credentials(interactive=True)
        username = username or cred_username
        password = password or cred_password

    if not username or not password:
        print("错误：未提供登录凭证")
        return False

    print(f"正在登录（用户名: {username}）...")
    if login.login(username, password):
        print("✓ 登录成功")
        login.save_cookies()
        return True
    else:
        print("✗ 登录失败")
        return False


def run_interactive_mode(
    login: SEULogin,
    course_query: SEUCourseQuery,
    course_select: SEUCourseSelect,
    username: Optional[str] = None,
    password: Optional[str] = None,
) -> None:
    """交互式命令行模式

    提示用户输入学号、密码、验证码等信息，显示可选课程列表，
    用户选择要选的课程后执行选课操作。

    Args:
        login: SEULogin 实例
        course_query: SEUCourseQuery 实例
        course_select: SEUCourseSelect 实例
        username: 用户名（可选）
        password: 密码（可选）
    """
    print("=" * 50)
    print("SEU 抢课脚本 - 交互式模式")
    print("=" * 50)

    # 步骤1：登录
    print("\n[步骤 1/4] 登录")

    # 尝试加载 Cookie
    if login.load_cookies():
        print("检测到已保存的 Cookie，尝试恢复会话...")
        if login.check_login_status():
            print("✓ Cookie 有效，已恢复登录状态")
        else:
            print("✗ Cookie 已过期，需要重新登录")
            login.session.cookies.clear()
            if not _handle_login(login, username, password):
                return
    else:
        if not _handle_login(login, username, password):
            return

    # 步骤2：查询课程
    print("\n[步骤 2/4] 查询可选课程")
    courses = course_query.get_selectable_courses()
    if not courses:
        print("未获取到课程数据")
        return
    course_query.print_courses(courses)

    # 步骤3：选择课程
    print("\n[步骤 3/4] 选择课程")
    course_id = input("请输入要选择的课程ID: ").strip()
    if not course_id:
        print("未输入课程ID")
        return

    # 步骤4：确认选课
    print(f"\n[步骤 4/4] 确认选课")
    confirm = input(f"确认选择课程 {course_id}？(y/n): ").strip().lower()
    if confirm == "y":
        result = course_select.select_course(course_id)
        if result.get("success"):
            print(f"✓ 选课成功: {result.get('message', '')}")
        else:
            print(f"✗ 选课失败: {result.get('message', '')}")
    else:
        print("已取消选课")


def run_auto_mode(
    login: SEULogin,
    course_query: SEUCourseQuery,
    course_select: SEUCourseSelect,
    monitor: SEUCourseMonitor,
    user_config: dict[str, Any],
    username: Optional[str] = None,
    password: Optional[str] = None,
) -> None:
    """自动化抢课模式

    自动登录、并发监控目标课程余量、有余量时自动选课。

    Args:
        login: SEULogin 实例
        course_query: SEUCourseQuery 实例
        course_select: SEUCourseSelect 实例
        monitor: SEUCourseMonitor 实例
        user_config: 用户配置字典
        username: 学号（可选）
        password: 密码（可选）
    """
    print("=" * 50)
    print("SEU 抢课脚本 - 自动模式")
    print("=" * 50)

    # 获取课程ID列表
    course_ids = user_config.get("course_ids", [])
    if not course_ids:
        print("错误：配置文件中未指定 course_ids")
        return

    print(f"目标课程: {course_ids}")

    # 登录
    if login.load_cookies():
        if login.check_login_status():
            print("✓ Cookie 有效，已恢复登录状态")
        else:
            print("Cookie 已过期，重新登录...")
            login.session.cookies.clear()
            if not _handle_login(login, username, password):
                return
    else:
        if not _handle_login(login, username, password):
            return

    # 获取监控配置
    monitor_interval = user_config.get("monitor_interval", config.MONITOR_INTERVAL)
    max_workers = user_config.get("max_workers", config.MAX_WORKERS)

    # 定义自动选课回调
    def auto_select_callback(course_id: str, remain: int) -> bool:
        """当监控到有余量时自动选课

        Args:
            course_id: 课程 ID
            remain: 当前余量

        Returns:
            bool: 选课成功返回 True，否则返回 False
        """
        if remain > 0:
            logger.info(f"课程 {course_id} 有余量 {remain}，正在选课...")
            result = course_select.select_course(course_id)
            if result.get("success"):
                logger.info(f"✓ 课程 {course_id} 选课成功: {result.get('message', '')}")
                return True
            else:
                logger.warning(f"✗ 课程 {course_id} 选课失败: {result.get('message', '')}")
        return False

    # 启动并发监控
    print(f"启动并发监控（间隔 {monitor_interval} 秒，{max_workers} 线程）...")
    print("按 Ctrl+C 停止监控")

    try:
        monitor.start_concurrent_monitor(
            course_ids=course_ids,
            interval=monitor_interval,
            max_workers=max_workers,
            callback=auto_select_callback,
        )
    except KeyboardInterrupt:
        print("\n收到中断信号，停止监控...")
        monitor.stop()
        print("监控已停止")


def main() -> None:
    """主入口

    解析命令行参数，加载配置，创建模块实例，根据模式执行对应流程。
    """
    parser = argparse.ArgumentParser(description="SEU 抢课脚本")

    # 模式参数（互斥）
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument("--interactive", "-i", action="store_true", help="交互式模式")
    mode_group.add_argument("--auto", "-a", action="store_true", help="自动模式（从配置文件读取）")
    mode_group.add_argument("--config", "-c", type=str, default="config.json", help="配置文件路径")

    # 可选参数
    parser.add_argument("--username", "-u", type=str, help="用户名（覆盖配置文件）")
    parser.add_argument("--password", "-p", type=str, help="密码（覆盖配置文件）")
    parser.add_argument("--log-level", type=str, default="INFO", choices=["DEBUG", "INFO", "WARNING", "ERROR"], help="日志级别")
    parser.add_argument("--log-file", type=str, default="seu_course.log", help="日志文件路径")

    args = parser.parse_args()

    # 配置日志
    setup_logging(args.log_level, args.log_file)

    # 加载配置文件
    user_config = load_config(args.config)

    # 提取共享配置参数
    shared_config: dict[str, Any] = {
        "base_url": user_config.get("base_url", config.BASE_URL),
        "timeout": user_config.get("timeout", config.TIMEOUT),
        "max_retries": user_config.get("max_retries", config.MAX_RETRIES),
        "retry_interval": user_config.get("retry_interval", config.RETRY_INTERVAL),
    }

    # 创建 Session
    session = requests.Session()

    # 创建各模块实例（传递共享配置）
    login = SEULogin(session=session, **shared_config)
    course_query = SEUCourseQuery(session=session, **shared_config)
    course_select = SEUCourseSelect(session=session, **shared_config)
    monitor = SEUCourseMonitor(session=session, **shared_config)

    # 获取凭证
    username = args.username or user_config.get("username")
    password = args.password or user_config.get("password")

    try:
        if args.interactive:
            run_interactive_mode(login, course_query, course_select, username, password)
        elif args.auto:
            run_auto_mode(login, course_query, course_select, monitor, user_config, username, password)
        else:
            # 默认：交互模式
            run_interactive_mode(login, course_query, course_select, username, password)
    except KeyboardInterrupt:
        print("\n\n用户中断，退出程序")
        sys.exit(0)
    except Exception as e:
        logger.error("程序运行出错: %s", e, exc_info=True)
        print(f"✗ 程序运行出错: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

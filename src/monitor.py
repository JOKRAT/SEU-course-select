"""
SEU 抢课脚本 - 余量监控模块

提供 SEUCourseMonitor 类，负责监控课程余量变化，
支持单课程监控、多课程监控、持续监控直到有名额，以及并发监控。
"""

import logging
import time
from typing import Optional, Callable, List
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

from src import config
from src.utils import _request_with_retry, json_response_parser

logger = logging.getLogger(__name__)


class SEUCourseMonitor:
    """课程余量监控模块"""

    def __init__(
        self,
        session: requests.Session,
        base_url: str = config.BASE_URL,
        headers: Optional[dict] = None,
        timeout: int = config.TIMEOUT,
        max_retries: int = config.MAX_RETRIES,
        retry_interval: float = config.RETRY_INTERVAL,
    ):
        self.session = session
        self.base_url = base_url.rstrip("/")
        self.headers = headers or config.HEADERS
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_interval = retry_interval
        self._running = False

    def _get_course_remain(self, course_id: str) -> Optional[int]:
        """
        获取课程余量

        Args:
            course_id: 课程ID

        Returns:
            余量（int），获取失败返回 None
        """
        url = f"{self.base_url}/course/detail/{course_id}"

        parser = json_response_parser(expected_fields=["code", "data"])
        result = _request_with_retry(
            session=self.session,
            method="GET",
            url=url,
            headers=self.headers,
            timeout=self.timeout,
            max_retries=self.max_retries,
            retry_interval=self.retry_interval,
            parse_response=parser,
            action_desc=f"查询课程余量（{course_id}）",
            default_return={},
        )

        if not result:
            return None

        data = result.get("data") or result
        if isinstance(data, dict):
            # 尝试多种可能的余量字段名
            for field in ["remainCount", "remain", "available", "free", "surplus", "syl"]:
                if field in data:
                    remain = data[field]
                    try:
                        return int(remain)
                    except (ValueError, TypeError):
                        continue

        return None

    def monitor_course(
        self,
        course_id: str,
        interval: float = config.MONITOR_INTERVAL,
        callback: Callable[[str, Optional[int]], None] | None = None,
    ) -> None:
        """监控单个课程余量

        以固定间隔持续查询指定课程的余量，并在每次查询后调用回调函数。
        可通过设置 self._running = False 来停止监控。

        Args:
            course_id: 课程 ID
            interval: 查询间隔（秒），默认使用 config 中的配置
            callback: 回调函数，接收课程 ID 和当前余量两个参数。
                      例如：callback("12345", 10)
                      当余量大于 0 时，可在回调中触发选课操作。
        """
        self._running = True
        logger.info("开始监控课程 %s，间隔 %.2f 秒", course_id, interval)

        while self._running:
            remain = self._get_course_remain(course_id)

            if remain is not None:
                logger.info("课程 %s 当前余量：%d", course_id, remain)

                # 调用回调函数
                if callback:
                    try:
                        callback(course_id, remain)
                    except Exception as e:
                        logger.error("回调函数执行出错：%s", e)
            else:
                logger.warning("课程 %s 余量查询失败", course_id)

            # 等待指定间隔
            time.sleep(interval)

        logger.info("课程 %s 监控已停止", course_id)

    def monitor_courses(
        self,
        course_ids: list[str],
        interval: float = config.MONITOR_INTERVAL,
        callback: Callable[[str, Optional[int]], None] | None = None,
    ) -> None:
        """同时监控多个课程余量

        依次查询多门课程的余量，每轮查询结束后等待指定间隔。

        Args:
            course_ids: 课程 ID 列表
            interval: 每轮查询间隔（秒），默认使用 config 中的配置
            callback: 回调函数，接收课程 ID 和当前余量两个参数
        """
        if not course_ids:
            logger.warning("监控课程列表为空")
            return

        self._running = True
        logger.info(
            "开始监控 %d 门课程，间隔 %.2f 秒", len(course_ids), interval
        )

        while self._running:
            for course_id in course_ids:
                if not self._running:
                    break

                remain = self._get_course_remain(course_id)

                if remain is not None:
                    logger.info("课程 %s 当前余量：%d", course_id, remain)

                    # 调用回调函数
                    if callback:
                        try:
                            callback(course_id, remain)
                        except Exception as e:
                            logger.error("回调函数执行出错：%s", e)
                else:
                    logger.warning("课程 %s 余量查询失败", course_id)

            # 等待指定间隔后再开始下一轮查询
            if self._running:
                time.sleep(interval)

        logger.info("多课程监控已停止")

    def monitor_until_available(
        self,
        course_id: str,
        max_attempts: int = config.MAX_MONITOR_ATTEMPTS,
        interval: float = config.MONITOR_INTERVAL,
    ) -> bool:
        """监控直到课程有名额

        持续监控指定课程，直到出现余量（余量 > 0）或达到最大尝试次数。

        Args:
            course_id: 课程 ID
            max_attempts: 最大尝试次数，0 表示无限重试，默认使用 config 中的配置
            interval: 查询间隔（秒），默认使用 config 中的配置

        Returns:
            bool: 发现余量返回 True，达到最大次数仍未发现返回 False
        """
        attempt = 0
        logger.info(
            "开始监控课程 %s 直到有名额（最大尝试次数：%s）",
            course_id,
            "无限" if max_attempts == 0 else str(max_attempts),
        )

        while True:
            attempt += 1

            # 检查是否达到最大尝试次数
            if max_attempts > 0 and attempt > max_attempts:
                logger.info(
                    "课程 %s 监控已达最大尝试次数 %d，停止监控",
                    course_id, max_attempts,
                )
                return False

            remain = self._get_course_remain(course_id)

            if remain is not None and remain > 0:
                logger.info(
                    "课程 %s 出现余量！剩余名额：%d（第 %d 次查询）",
                    course_id, remain, attempt,
                )
                return True

            if attempt % 10 == 0:
                logger.info(
                    "课程 %s 暂无余量，已查询 %d 次...", course_id, attempt
                )

            time.sleep(interval)

    def start_concurrent_monitor(
        self,
        course_ids: list[str],
        max_workers: int = config.MAX_WORKERS,
        interval: float = config.MONITOR_INTERVAL,
        callback: Callable[[str, Optional[int]], None] | None = None,
    ) -> None:
        """并发监控多门课程

        使用线程池并发监控多门课程的余量，每门课程在独立的线程中运行。

        Args:
            course_ids: 课程 ID 列表
            max_workers: 最大并发线程数，默认使用 config 中的配置
            interval: 每个课程的查询间隔（秒），默认使用 config 中的配置
            callback: 回调函数，接收课程 ID 和当前余量两个参数
        """
        if not course_ids:
            logger.warning("并发监控课程列表为空")
            return

        logger.info(
            "启动并发监控：%d 门课程，%d 个线程",
            len(course_ids), max_workers,
        )

        # 使用线程池并发执行监控任务
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # 提交所有监控任务
            future_to_course = {
                executor.submit(
                    self.monitor_course, course_id, interval, callback
                ): course_id
                for course_id in course_ids
            }

            # 等待所有任务完成（或被打断）
            try:
                for future in as_completed(future_to_course):
                    course_id = future_to_course[future]
                    try:
                        future.result()
                    except Exception as e:
                        logger.error(
                            "课程 %s 监控线程异常退出：%s", course_id, e
                        )
            except KeyboardInterrupt:
                logger.info("收到中断信号，停止所有监控...")
                self.stop()
                # 等待所有线程结束
                for future in future_to_course:
                    future.cancel()

        logger.info("并发监控已全部停止")

    def stop(self) -> None:
        """停止所有监控任务

        设置运行标志为 False，各监控线程会在下一次循环检测时退出。
        """
        self._running = False
        logger.info("监控停止信号已发送")

"""
SEU 抢课脚本 - 选课模块

提供 SEUCourseSelect 类，负责执行选课、退课操作，
解析选课结果，以及支持批量选课功能。
"""

import logging
from typing import Optional

import requests

from src import config
from src.utils import _request_with_retry, json_response_parser

logger = logging.getLogger(__name__)


class SEUCourseSelect:
    """选课操作模块"""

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

    def select_course(self, course_id: str, **kwargs) -> dict:
        """
        选择课程

        Args:
            course_id: 课程ID
            **kwargs: 额外的请求参数（如选课学期等）

        Returns:
            选课结果字典，包含 success 和 message 字段
        """
        url = f"{self.base_url}/course/select"
        json_data = {"courseId": course_id, **kwargs}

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
            action_desc=f"选课（{course_id}）",
            default_return={},
        )

        return self._parse_select_result(result)

    def drop_course(self, course_id: str, **kwargs) -> dict:
        """
        退选课程

        Args:
            course_id: 课程ID
            **kwargs: 额外的请求参数

        Returns:
            退课结果字典，包含 success 和 message 字段
        """
        url = f"{self.base_url}/course/drop"
        json_data = {"courseId": course_id, **kwargs}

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
            action_desc=f"退课（{course_id}）",
            default_return={},
        )

        return self._parse_select_result(result)

    def _parse_select_result(self, result: Optional[dict]) -> dict:
        """解析选课/退课结果"""
        if not result:
            return {"success": False, "message": "请求失败，未获取到响应"}

        # 兼容多种响应格式
        if result.get("code") == 200 or result.get("code") == "200":
            return {"success": True, "message": result.get("message", "操作成功")}

        if result.get("success"):
            return {"success": True, "message": result.get("message", "操作成功")}

        return {
            "success": False,
            "message": result.get("message", result.get("msg", "操作失败")),
        }

    def batch_select(self, course_ids: list, interval: float = 0.5) -> list[dict]:
        """
        批量选课

        Args:
            course_ids: 课程ID列表
            interval: 每次选课间隔（秒）

        Returns:
            选课结果列表
        """
        import time

        results = []
        for i, course_id in enumerate(course_ids):
            logger.info(f"批量选课：第 {i + 1}/{len(course_ids)} 门 - {course_id}")
            result = self.select_course(course_id)
            results.append({"course_id": course_id, **result})
            if i < len(course_ids) - 1:
                time.sleep(interval)
        return results

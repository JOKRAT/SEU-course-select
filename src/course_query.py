"""
SEU 抢课脚本 - 课程查询模块

提供 SEUCourseQuery 类，负责查询可选课程列表、获取课程详细信息、
搜索课程以及解析和格式化展示课程信息。
"""

import json
import logging
from typing import Any, Optional

import requests

from src.config import BASE_URL, HEADERS, MAX_RETRIES, RETRY_INTERVAL, TIMEOUT
from src.utils import _request_with_retry, json_response_parser

# 创建模块级日志记录器
logger = logging.getLogger(__name__)


class SEUCourseQuery:
    """东南大学选课系统课程查询器

    负责查询可选课程列表、获取课程详细信息、搜索课程等操作。

    Attributes:
        session: requests.Session 对象，用于维持会话
        base_url: 选课系统基础 URL
    """

    def __init__(
        self,
        session: requests.Session,
        base_url: str = BASE_URL,
        headers: Optional[dict] = None,
        timeout: int = TIMEOUT,
        max_retries: int = MAX_RETRIES,
        retry_interval: float = RETRY_INTERVAL,
    ) -> None:
        """初始化课程查询器

        Args:
            session: requests.Session 对象，用于维持 HTTP 会话
            base_url: 选课系统基础 URL，默认使用 config 中的配置
            headers: 自定义请求头，默认使用 config 中的 HEADERS
            timeout: 请求超时时间（秒），默认使用 config 中的 TIMEOUT
            max_retries: 最大重试次数，默认使用 config 中的 MAX_RETRIES
            retry_interval: 重试间隔（秒），默认使用 config 中的 RETRY_INTERVAL
        """
        self.session = session
        self.base_url = base_url.rstrip("/")
        self.headers = headers or HEADERS
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_interval = retry_interval

    def get_selectable_courses(self, page: int = 1, page_size: int = 20) -> Optional[dict]:
        """获取可选课程列表

        分页查询当前学期所有可选课程。

        Args:
            page: 页码，从 1 开始，默认为 1
            page_size: 每页数量，默认为 20

        Returns:
            dict | None: 包含 "records" 和 "total" 的字典，查询失败返回 None
        """
        url = f"{self.base_url}/course/selectable"
        params = {"page": page, "pageSize": page_size}

        parser = json_response_parser(data_key="data", expected_fields=["records", "total"])
        return _request_with_retry(
            session=self.session,
            method="GET",
            url=url,
            params=params,
            headers=self.headers,
            timeout=self.timeout,
            max_retries=self.max_retries,
            retry_interval=self.retry_interval,
            parse_response=parser,
            action_desc="获取可选课程列表",
        )

    def get_course_detail(self, course_id: str) -> Optional[dict]:
        """获取课程详细信息

        根据课程 ID 查询课程的详细信息，包括上课时间、地点、教师、余量等。

        Args:
            course_id: 课程 ID

        Returns:
            dict | None: 课程详细信息字典，查询失败返回 None
        """
        url = f"{self.base_url}/course/detail/{course_id}"

        parser = json_response_parser(expected_fields=["code", "data"])
        return _request_with_retry(
            session=self.session,
            method="GET",
            url=url,
            headers=self.headers,
            timeout=self.timeout,
            max_retries=self.max_retries,
            retry_interval=self.retry_interval,
            parse_response=parser,
            action_desc=f"获取课程详情（{course_id}）",
        )

    def search_courses(self, keyword: str, page: int = 1, page_size: int = 20) -> Optional[dict]:
        """搜索课程

        根据关键词搜索课程。

        Args:
            keyword: 搜索关键词（课程名称、课程编号等）
            page: 页码，从 1 开始，默认为 1
            page_size: 每页数量，默认为 20

        Returns:
            dict | None: 包含 "records" 和 "total" 的字典，查询失败返回 None
        """
        url = f"{self.base_url}/course/search"
        params = {"keyword": keyword, "page": page, "pageSize": page_size}

        parser = json_response_parser(data_key="data", expected_fields=["records", "total"])
        return _request_with_retry(
            session=self.session,
            method="GET",
            url=url,
            params=params,
            headers=self.headers,
            timeout=self.timeout,
            max_retries=self.max_retries,
            retry_interval=self.retry_interval,
            parse_response=parser,
            action_desc=f"搜索课程（{keyword}）",
        )

    def print_courses(self, courses_data: Optional[dict]) -> None:
        """格式化打印课程列表

        将课程列表以表格形式打印到控制台，方便查看。

        Args:
            courses_data: 包含 "records" 和 "total" 的字典，或 None
        """
        if not courses_data:
            print("没有课程数据")
            return

        records = courses_data.get("records", [])
        if not records:
            print("没有找到课程")
            return

        # 动态字段映射：从第一条记录推断字段名
        first = records[0] if records else {}
        field_mapping = {
            "课程名称": ["courseName", "name", "course_name", "kcmc"],
            "课程代码": ["courseCode", "code", "course_code", "kcdm"],
            "教师": ["teacher", "teacherName", "teacher_name", "jsxm"],
            "学分": ["credit", "credits", "xf"],
            "容量": ["capacity", "totalCapacity", "total_capacity", "zrs"],
            "已选": ["selected", "selectedCount", "selected_count", "yxrs"],
            "余量": ["remain", "remainCount", "available", "free", "surplus", "syl"],
            "时间": ["time", "schedule", "classTime", "class_time", "sksj"],
            "地点": ["location", "place", "classroom", "class_room", "skdd"],
        }

        # 一次遍历完成字段匹配
        matched_fields = {}
        for display_name, candidates in field_mapping.items():
            for candidate in candidates:
                if candidate in first:
                    matched_fields[display_name] = candidate
                    break

        # 打印表头
        header = " | ".join(matched_fields.keys())
        print(f"\n{'=' * len(header)}")
        print(header)
        print(f"{'=' * len(header)}")

        # 打印数据行
        for course in records:
            row = []
            for display_name, field_name in matched_fields.items():
                value = course.get(field_name, "")
                # 处理嵌套字段
                if isinstance(value, dict):
                    value = json.dumps(value, ensure_ascii=False)
                row.append(str(value))
            print(" | ".join(row))

        # 打印分页信息
        total = courses_data.get("total", len(records))
        print(f"\n共 {total} 门课程，当前显示 {len(records)} 门")

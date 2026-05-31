"""
SEU 抢课脚本 - 配置文件

包含所有可配置项，如选课系统 URL、接口路径、请求头模板等。
所有可变参数集中在此文件中，方便统一管理。
"""

# ============================================================
# 选课系统基础配置
# ============================================================

# 选课系统基础 URL（占位符，请替换为实际地址）
BASE_URL: str = "https://选课系统.example.com"

# 登录接口路径（占位符，请通过抓包确定实际路径）
LOGIN_URL: str = "/auth/login"

# 课程查询接口路径（占位符，请通过抓包确定实际路径）
COURSE_QUERY_URL: str = "/course/selectable"

# 课程详情接口路径（占位符，请通过抓包确定实际路径）
COURSE_DETAIL_URL: str = "/course/detail"

# 选课接口路径（占位符，请通过抓包确定实际路径）
SELECT_COURSE_URL: str = "/course/select"

# 退课接口路径（占位符，请通过抓包确定实际路径）
DROP_COURSE_URL: str = "/course/drop"

# 课程搜索接口路径（占位符，请通过抓包确定实际路径）
COURSE_SEARCH_URL: str = "/course/search"

# 登录状态检查接口（占位，需根据实际抓包结果替换）
CHECK_LOGIN_URL: str = f"{BASE_URL}/user/info"


# ============================================================
# 请求头配置
# ============================================================

# 默认请求头模板
HEADERS: dict = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Content-Type": "application/json;charset=UTF-8",
    "Origin": "https://选课系统.example.com",
    "Referer": "https://选课系统.example.com/",
}


# ============================================================
# 网络请求配置
# ============================================================

# 请求超时时间（秒）
TIMEOUT: int = 10

# 最大重试次数
MAX_RETRIES: int = 3

# 重试间隔（秒）
RETRY_INTERVAL: float = 1.0

# 请求间隔（秒），用于控制请求频率，避免被限流
REQUEST_INTERVAL: float = 0.5


# ============================================================
# 并发配置
# ============================================================

# 并发监控线程数
MAX_WORKERS: int = 5

# 并发监控默认间隔（秒）
MONITOR_INTERVAL: float = 1.0

# 最大监控尝试次数（0 表示无限）
MAX_MONITOR_ATTEMPTS: int = 0


# ============================================================
# 日志配置
# ============================================================

# 日志级别：DEBUG, INFO, WARNING, ERROR, CRITICAL
LOG_LEVEL: str = "INFO"

# 日志文件路径（None 表示只输出到控制台）
LOG_FILE: str | None = "seu_course_selector.log"

# 日志格式
LOG_FORMAT: str = "%(asctime)s [%(levelname)s] %(name)s - %(message)s"

# 日期时间格式
LOG_DATE_FORMAT: str = "%Y-%m-%d %H:%M:%S"


# ============================================================
# Cookie 配置
# ============================================================

# Cookie 文件保存路径
COOKIE_FILE_PATH: str = "cookies.json"

# Cookie 文件路径（与 COOKIE_FILE_PATH 相同，用于兼容）
COOKIE_PATH: str = COOKIE_FILE_PATH


# ============================================================
# 验证码配置
# ============================================================

# 验证码图片保存路径
CAPTCHA_IMAGE_PATH: str = "captcha.png"

# 是否启用自动验证码识别（需要额外配置）
ENABLE_AUTO_CAPTCHA: bool = False

# Playwright 配置
PLAYWRIGHT_HEADLESS: bool = False  # 浏览器是否无头模式
PLAYWRIGHT_TIMEOUT: int = 30000    # Playwright 操作超时（毫秒）

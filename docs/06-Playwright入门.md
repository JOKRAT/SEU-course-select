# 🎭 Playwright 入门 — 浏览器自动化工具

> 学习目标：掌握 Playwright 的基本用法，理解何时使用 requests、何时使用 Playwright，能够编写自动化脚本处理复杂交互

---

## 1. Playwright 简介

[`Playwright`](https://playwright.dev/python/) 是微软开发的现代浏览器自动化框架，支持 Chromium、Firefox、WebKit 三大浏览器引擎。

### 为什么 Playwright 比 Selenium 好？

| 特性 | Playwright | Selenium |
|------|-----------|----------|
| 安装 | 一行命令安装浏览器 | 需要单独下载 WebDriver |
| 速度 | 更快（CDP 协议） | 较慢（WebDriver 协议） |
| 稳定性 | 自动等待元素出现 | 需要显式等待 |
| API 设计 | 简洁现代 | 较复杂 |
| 网络拦截 | 原生支持 | 需要额外库 |
| 多浏览器 | Chromium + Firefox + WebKit | 支持更多但配置复杂 |
| 异步支持 | 原生支持 asyncio | 需要额外配置 |

### 安装

```bash
# 安装 Playwright 库
pip install playwright

# 安装浏览器（Chromium 是默认的，约 150MB）
playwright install chromium

# 如果需要所有浏览器
playwright install
```

验证安装：

```python
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)  # 启动浏览器
    page = browser.new_page()
    page.goto("https://www.baidu.com")
    print(page.title())  # 打印页面标题
    browser.close()
```

---

## 2. 基本用法

### 2.1 启动浏览器

```python
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    # 启动 Chromium 浏览器
    # headless=False: 显示浏览器窗口（调试时用）
    # headless=True: 无头模式（服务器上运行）
    browser = p.chromium.launch(headless=False)

    # 创建新页面（相当于打开一个新标签页）
    page = browser.new_page()

    # ... 执行操作 ...

    # 关闭浏览器
    browser.close()
```

### 2.2 打开页面

```python
page = browser.new_page()

# 访问 URL
page.goto("https://选课系统/login")

# 等待页面加载完成
page.wait_for_load_state("networkidle")  # 等待网络请求完成

# 设置超时时间（毫秒）
page.goto("https://选课系统/login", timeout=30000)  # 30秒超时
```

### 2.3 点击元素

```python
# 通过 CSS 选择器点击
page.click("#login-btn")              # 点击 id="login-btn" 的元素
page.click(".submit-button")          # 点击 class="submit-button" 的元素
page.click("button[type='submit']")   # 点击提交按钮

# 通过文本内容点击
page.click("text=登录")               # 点击包含"登录"文本的元素
page.click("text=确认选课")

# 通过 XPath
page.click("//button[contains(text(), '登录')]")
```

### 2.4 输入文本

```python
# 输入到输入框
page.fill("#username", "2024xxxx")    # 清空并输入
page.fill("#password", "your_password")

# 或者模拟键盘输入（更接近真实用户）
page.type("#username", "2024xxxx", delay=50)  # delay 模拟打字间隔
page.type("#password", "your_password", delay=50)

# 获取输入框的值
value = page.input_value("#username")
print(f"当前输入: {value}")
```

### 2.5 等待元素

```python
# 等待元素出现（Playwright 会自动等待，但可以显式控制）
page.wait_for_selector("#course-table")      # 等待元素出现
page.wait_for_selector(".error-message")     # 等待错误提示

# 等待特定文本出现
page.wait_for_selector("text=选课成功")

# 等待页面 URL 变化
page.wait_for_url("**/student/dashboard")

# 等待网络请求完成
page.wait_for_load_state("networkidle")
```

### 2.6 获取页面信息

```python
# 获取页面标题
title = page.title()

# 获取当前 URL
current_url = page.url

# 获取元素文本
text = page.text_content("#course-name")

# 获取元素属性
href = page.get_attribute("a.course-link", "href")

# 获取多个元素
courses = page.query_selector_all(".course-item")
for course in courses:
    name = course.text_content()
    print(f"课程: {name}")

# 获取页面 HTML
html = page.content()

# 截图
page.screenshot(path="screenshot.png", full_page=True)
```

---

## 3. 完整示例：自动登录流程

```python
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
import time

class SEUAutoLogin:
    """东南大学选课系统自动登录"""

    def __init__(self, headless=False):
        self.headless = headless
        self.browser = None
        self.page = None
        self.context = None

    def start(self):
        """启动浏览器"""
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch(
            headless=self.headless,
            args=[
                "--disable-blink-features=AutomationControlled",  # 隐藏自动化特征
            ]
        )
        self.context = self.browser.new_context(
            viewport={"width": 1280, "height": 720},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                       "AppleWebKit/537.36 (KHTML, like Gecko) "
                       "Chrome/120.0.0.0 Safari/537.36"
        )
        self.page = self.context.new_page()
        print("✅ 浏览器启动成功")

    def login(self, username: str, password: str) -> bool:
        """自动登录"""
        try:
            # 1. 访问登录页面
            print("正在访问登录页面...")
            self.page.goto("https://选课系统/login", timeout=30000)
            self.page.wait_for_load_state("networkidle")

            # 2. 输入用户名
            print("输入用户名...")
            self.page.fill("#username", username)

            # 3. 输入密码
            print("输入密码...")
            self.page.fill("#password", password)

            # 4. 处理验证码（如果有）
            captcha = self._handle_captcha()
            if captcha:
                self.page.fill("#captcha", captcha)

            # 5. 点击登录按钮
            print("点击登录按钮...")
            self.page.click("#login-btn")

            # 6. 等待登录结果
            self.page.wait_for_load_state("networkidle")

            # 7. 判断是否登录成功
            if "student" in self.page.url or "dashboard" in self.page.url:
                print("✅ 登录成功！")
                return True
            else:
                # 检查是否有错误提示
                error = self.page.text_content(".error-message")
                print(f"❌ 登录失败: {error or '未知错误'}")
                return False

        except PlaywrightTimeout:
            print("❌ 操作超时")
            return False
        except Exception as e:
            print(f"❌ 登录异常: {e}")
            return False

    def _handle_captcha(self):
        """处理验证码（占位方法，后续完善）"""
        # 检查是否有验证码输入框
        captcha_input = self.page.query_selector("#captcha")
        if captcha_input:
            print("⚠️ 检测到验证码，需要手动处理")
            # 这里可以集成验证码识别模块
            return None
        return None

    def get_cookies(self) -> dict:
        """获取当前页面的 Cookie"""
        cookies = self.context.cookies()
        return {cookie["name"]: cookie["value"] for cookie in cookies}

    def close(self):
        """关闭浏览器"""
        if self.browser:
            self.browser.close()
        if self.playwright:
            self.playwright.stop()
        print("浏览器已关闭")


# 使用示例
if __name__ == "__main__":
    auto_login = SEUAutoLogin(headless=False)  # 显示浏览器窗口

    try:
        auto_login.start()
        success = auto_login.login("2024xxxx", "your_password")

        if success:
            # 获取 Cookie，可以传给 requests 使用
            cookies = auto_login.get_cookies()
            print("获取到的 Cookie:", cookies)

            # 保持页面打开，方便观察
            input("按 Enter 键关闭浏览器...")

    finally:
        auto_login.close()
```

---

## 4. Playwright vs requests：什么时候用哪个？

### 决策树

```
开始
  │
  ├─ 接口是否可以直接调用？
  │    │
  │    ├─ 是 → 用 requests（更快、更轻量）
  │    │
  │    └─ 否 → 需要浏览器环境？
  │              │
  │              ├─ 需要执行 JavaScript → Playwright
  │              ├─ 需要处理验证码 → Playwright
  │              ├─ 需要复杂交互 → Playwright
  │              └─ 需要截图/PDF → Playwright
  │
  └─ 是否需要高并发？
       │
       ├─ 是 → requests（轻量，适合大量并发）
       └─ 否 → 两者皆可
```

### 对比表格

| 场景 | 推荐工具 | 原因 |
|------|---------|------|
| 登录 + 查询课程 | requests | 接口明确，速度快 |
| 需要处理验证码 | Playwright | 可以截图、模拟拖动 |
| 高并发抢课 | requests | 轻量，可开大量线程 |
| 参数加密复杂 | Playwright | 直接执行 JS 解密 |
| 页面数据渲染 | Playwright | 可以等待 DOM 渲染完成 |
| 批量数据抓取 | requests | 效率更高 |
| 需要截图/PDF | Playwright | 原生支持 |

### 最佳实践：两者结合

```python
import requests
from playwright.sync_api import sync_playwright

class HybridClient:
    """结合 Playwright 和 requests 的混合客户端"""

    def __init__(self):
        self.session = requests.Session()
        self.playwright = None
        self.browser = None

    def login_with_playwright(self, username: str, password: str) -> bool:
        """使用 Playwright 登录，获取 Cookie 后传给 requests"""
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch(headless=True)
        context = self.browser.new_context()
        page = context.new_page()

        try:
            # 用 Playwright 执行登录
            page.goto("https://选课系统/login")
            page.fill("#username", username)
            page.fill("#password", password)
            page.click("#login-btn")
            page.wait_for_load_state("networkidle")

            # 从浏览器获取 Cookie
            cookies = context.cookies()
            for cookie in cookies:
                self.session.cookies.set(cookie["name"], cookie["value"])

            print("✅ 通过 Playwright 登录成功，Cookie 已导入 requests")
            return True

        finally:
            self.browser.close()
            self.playwright.stop()

    def query_courses(self) -> list:
        """使用 requests 查询课程（更快）"""
        response = self.session.get(
            "https://选课系统/api/courses",
            params={"page": 1, "size": 20}
        )
        return response.json().get("data", {}).get("rows", [])

    def select_course(self, course_id: str) -> dict:
        """使用 requests 选课（更快）"""
        response = self.session.post(
            "https://选课系统/api/select",
            data={"courseId": course_id}
        )
        return response.json()
```

---

## 5. 高级用法

### 5.1 网络拦截

Playwright 可以拦截和修改网络请求，这在调试和分析时非常有用。

```python
def intercept_requests(page):
    """拦截网络请求并打印"""

    # 监听请求
    page.on("request", lambda request: print(
        f"➡️ {request.method} {request.url}"
    ))

    # 监听响应
    page.on("response", lambda response: print(
        f"⬅️ {response.status} {response.url}"
    ))

    # 拦截并修改请求
    def handle_route(route):
        headers = route.request.headers
        headers["Custom-Header"] = "custom-value"
        route.continue_(headers=headers)

    page.route("**/api/**", handle_route)  # 只拦截 API 请求


# 使用
page = browser.new_page()
intercept_requests(page)
page.goto("https://选课系统")
```

### 5.2 保存和加载登录状态

```python
# 保存登录状态（Cookie + LocalStorage）
context.storage_state(path="login_state.json")

# 下次直接加载状态，无需重新登录
context = browser.new_context(storage_state="login_state.json")
page = context.new_page()
page.goto("https://选课系统/student/dashboard")
# 直接进入已登录状态
```

### 5.3 处理新标签页和弹窗

```python
# 监听新页面
with page.expect_popup() as popup_info:
    page.click("a[target='_blank']")  # 点击打开新标签页的链接

new_page = popup_info.value
new_page.wait_for_load_state()
print(f"新页面标题: {new_page.title()}")

# 处理弹窗
page.on("dialog", lambda dialog: dialog.accept())  # 自动确认弹窗
# 或
page.on("dialog", lambda dialog: dialog.dismiss())  # 自动取消弹窗
```

### 5.4 执行 JavaScript

```python
# 在页面中执行 JavaScript
result = page.evaluate("""
    () => {
        return {
            title: document.title,
            url: window.location.href,
            cookies: document.cookie
        }
    }
""")
print(result)

# 修改页面属性
page.evaluate("document.title = 'Modified Title'")

# 调用页面中的函数
page.evaluate("someFunction()")
```

---

## 6. 常见问题

### 6.1 被检测为自动化工具

```python
# 方法一：禁用自动化特征
browser = p.chromium.launch(
    args=["--disable-blink-features=AutomationControlled"]
)

# 方法二：注入反检测脚本
page.add_init_script("""
    // 覆盖 navigator.webdriver 属性
    Object.defineProperty(navigator, 'webdriver', {
        get: () => undefined
    });
""")
```

### 6.2 元素定位不到

```python
# 方法一：增加等待时间
page.wait_for_selector("#dynamic-element", timeout=10000)

# 方法二：使用更灵活的选择器
page.click("button:has-text('登录')")  # 包含文本
page.click("input[type='submit']")     # 属性选择器

# 方法三：使用 XPath
page.click("//div[@class='btn' and contains(text(), '确认')]")

# 方法四：截图调试
page.screenshot(path="debug.png")
```

### 6.3 处理 iframe

```python
# 切换到 iframe
frame = page.frame("iframe-name")
# 或
frame = page.frame_locator("#iframe-id")

# 在 iframe 中操作
frame.fill("#username", "2024xxxx")
frame.click("#login-btn")
```

---

## 7. 🔬 动手练习

### 练习 1：自动搜索

```python
# 使用 Playwright 自动在百度搜索
# 1. 打开 https://www.baidu.com
# 2. 在搜索框输入 "Python 教程"
# 3. 点击搜索按钮
# 4. 等待搜索结果加载
# 5. 截图保存搜索结果
```

### 练习 2：获取 Cookie 并传给 requests

```python
# 1. 用 Playwright 登录一个网站
# 2. 从浏览器获取 Cookie
# 3. 将 Cookie 导入 requests.Session()
# 4. 用 requests 发送请求，验证是否已登录
# 5. 对比两种方式的速度差异
```

### 练习 3：监控页面变化

```python
# 1. 打开一个包含动态内容的页面
# 2. 每隔 5 秒检查页面内容是否变化
# 3. 如果检测到变化（如新课程出现），打印提示
# 4. 使用 page.evaluate() 获取页面数据
```

---

## 📌 核心要点

1. **Playwright 是比 Selenium 更好的浏览器自动化工具**，安装简单、速度更快
2. **`pip install playwright` + `playwright install chromium`** — 安装和配置
3. **基本操作**：`goto()` 打开页面、`fill()` 输入文本、`click()` 点击元素
4. **Playwright vs requests**：复杂交互用 Playwright，高效请求用 requests
5. **最佳实践**：用 Playwright 登录获取 Cookie，传给 requests 执行后续操作
6. **保存登录状态**：`context.storage_state()` 避免重复登录
7. **网络拦截**：`page.route()` 可以拦截和修改请求
8. **反检测**：使用 `--disable-blink-features=AutomationControlled` 参数

---

> **下一步**：学习 [`07-并发编程.md`](07-并发编程.md) 掌握并发请求技术，提升抢课成功率

# 📦 Python requests 网络请求库

> 学习目标：掌握 Python requests 库的核心用法，能够发送 HTTP 请求并处理响应，为编写抢课脚本打好基础

---

## 1. requests 库简介

[`requests`](https://requests.readthedocs.io/) 是 Python 中最流行的 HTTP 请求库，以简洁优雅的 API 著称。相比 Python 内置的 `urllib`，requests 的代码量减少 50% 以上，可读性也更好。

### 安装

```bash
pip install requests
```

验证安装：

```python
import requests
print(requests.__version__)  # 例如 2.31.0
```

---

## 2. 发送 GET 请求

`GET` 用于从服务器获取数据，参数拼接在 URL 中。

### 基本用法

```python
import requests

# 最简单的 GET 请求
response = requests.get("https://api.example.com/courses")
print(response.text)  # 打印响应内容（字符串）
```

### 带查询参数的 GET 请求

```python
# 方式一：参数拼在 URL 中
response = requests.get("https://api.example.com/courses?page=1&size=20")

# 方式二（推荐）：使用 params 参数
params = {
    "page": 1,
    "size": 20,
    "keyword": "Python"
}
response = requests.get("https://api.example.com/courses", params=params)
# 实际请求的 URL: https://api.example.com/courses?page=1&size=20&keyword=Python
```

---

## 3. 发送 POST 请求

`POST` 用于向服务器提交数据，参数放在请求体中。

### 表单格式（Form）

```python
# 模拟表单提交（Content-Type: application/x-www-form-urlencoded）
login_data = {
    "username": "2024xxxx",
    "password": "your_password",
    "captcha": "abcd"
}
response = requests.post("https://选课系统/api/login", data=login_data)
```

### JSON 格式

```python
# 发送 JSON 数据（Content-Type: application/json）
import json

login_data = {
    "username": "2024xxxx",
    "password": "your_password"
}
response = requests.post("https://选课系统/api/login", json=login_data)
# 使用 json= 参数会自动设置 Content-Type: application/json
```

> **💡 提示**：`data=` 和 `json=` 的区别：
> - `data=` → 表单格式（`application/x-www-form-urlencoded`）
> - `json=` → JSON 格式（`application/json`）
> - 选课系统通常使用表单格式，但现代 API 更多使用 JSON

---

## 4. 设置请求头（Headers）

请求头用于告诉服务器客户端的身份和偏好。在抢课脚本中，正确设置请求头至关重要。

### 常用请求头

```python
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://选课系统/login",
    "Content-Type": "application/x-www-form-urlencoded",
    "Accept": "application/json, text/plain, */*",
    "Origin": "https://选课系统"
}

response = requests.post("https://选课系统/api/login",
                         data=login_data,
                         headers=headers)
```

### 各请求头的作用

| 请求头 | 作用 | 不设置的后果 |
|--------|------|-------------|
| `User-Agent` | 标识浏览器类型 | 服务器可能拒绝非浏览器请求 |
| `Referer` | 标识来源页面 | 服务器可能校验来源，拒绝请求 |
| `Content-Type` | 声明数据格式 | 服务器可能无法解析请求体 |
| `Origin` | 标识请求来源域名 | CORS 校验可能失败 |
| `Accept` | 声明期望的响应格式 | 可能返回 HTML 而非 JSON |

> **⭐ 核心原则**：从浏览器抓包中复制完整的请求头，尽可能模拟真实浏览器行为。

---

## 5. ⭐ `requests.Session()` — 自动管理 Cookie

这是抢课脚本中**最重要**的用法。`Session` 对象会自动保存服务器返回的 Cookie，并在后续请求中自动携带。

### 为什么需要 Session？

```python
# ❌ 错误做法：每次请求独立，Cookie 丢失
requests.post("https://选课系统/api/login", data=login_data)
# 服务器返回的 Cookie 没有被保存

requests.get("https://选课系统/api/courses")
# 没有 Cookie → 服务器认为未登录 → 返回 401
```

```python
# ✅ 正确做法：使用 Session 自动管理 Cookie
session = requests.Session()

# 第一次请求：登录
response1 = session.post("https://选课系统/api/login", data=login_data)
# Session 自动保存了服务器返回的 Cookie

# 后续请求：自动携带 Cookie
response2 = session.get("https://选课系统/api/courses")
# 服务器识别出已登录用户，返回课程列表
```

### Session 的完整用法

```python
import requests

# 创建 Session 对象
session = requests.Session()

# 设置全局请求头（所有请求都会携带）
session.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) ...",
    "Referer": "https://选课系统/"
})

# 设置全局超时时间
session.timeout = 10

# 第一步：访问登录页面（获取验证码等）
response = session.get("https://选课系统/login")

# 第二步：登录
login_data = {"username": "2024xxxx", "password": "123456"}
response = session.post("https://选课系统/api/login", data=login_data)

# 查看当前保存的 Cookie
print("当前 Cookie:", session.cookies.get_dict())
# 输出: {'JSESSIONID': 'ABC123XYZ', 'OTHER_COOKIE': 'value'}

# 第三步：查询课程（自动携带 Cookie）
response = session.get("https://选课系统/api/courses", params={"page": 1})

# 第四步：选课（自动携带 Cookie）
select_data = {"courseId": "12345"}
response = session.post("https://选课系统/api/select", data=select_data)
```

### Session 的工作原理

```
session = requests.Session()
     │
     ▼
  ┌─────────────────────┐
  │  Session 对象        │
  │  ├── headers: {...}  │  ← 全局请求头
  │  ├── cookies: {...}  │  ← 自动管理的 Cookie 容器
  │  └── timeout: 10     │  ← 全局超时
  └─────────────────────┘
     │
     ├── POST /login  → 服务器返回 Set-Cookie
     │                    ↓
     │               Session 自动保存 Cookie
     │
     ├── GET /courses → 自动携带 Cookie
     │                    ↓
     │               服务器识别已登录用户
     │
     └── POST /select → 自动携带 Cookie
                         ↓
                    服务器验证通过，执行选课
```

---

## 6. 处理响应

### 常用响应属性

```python
response = session.get("https://api.example.com/courses")

# 状态码
print(response.status_code)      # 200
print(response.ok)               # True（status_code < 400）

# 响应内容
print(response.text)             # 字符串形式（HTML / JSON 文本）
print(response.content)          # 字节形式（用于图片、文件等）

# 响应头
print(response.headers)          # 所有响应头
print(response.headers.get("Set-Cookie"))  # 获取特定响应头

# 响应 URL（可能经过重定向）
print(response.url)              # 最终请求的 URL

# 编码
print(response.encoding)         # 响应编码（如 utf-8）
response.encoding = "utf-8"      # 手动设置编码
```

### 解析 JSON 响应

选课系统的 API 通常返回 JSON 格式的数据：

```python
# 假设服务器返回：
# {"code": 200, "message": "成功", "data": {"total": 100, "rows": [...]}}

response = session.get("https://选课系统/api/courses")

# 解析 JSON
data = response.json()  # 自动将 JSON 字符串转为 Python 字典

# 访问数据
print(data["code"])      # 200
print(data["message"])   # "成功"
print(data["data"]["total"])  # 100

# 遍历课程列表
for course in data["data"]["rows"]:
    print(course["name"], course["teacher"], course["remain"])
```

### 响应状态码判断

```python
response = session.post("https://选课系统/api/select", data={"courseId": "12345"})

if response.status_code == 200:
    result = response.json()
    if result.get("code") == 200:
        print("✅ 选课成功！")
    elif result.get("code") == 400:
        print("❌ 选课失败：", result.get("message"))
    else:
        print("⚠️ 未知状态：", result)
else:
    print(f"❌ HTTP 错误：{response.status_code}")
```

---

## 7. 异常处理

网络请求可能因各种原因失败，必须做好异常处理。

### 常见异常类型

```python
import requests
from requests.exceptions import Timeout, ConnectionError, RequestException

try:
    response = session.get(
        "https://选课系统/api/courses",
        timeout=5  # 超时时间（秒）
    )
    response.raise_for_status()  # 状态码 >= 400 时抛出异常
    data = response.json()
    print("请求成功:", data)

except Timeout:
    print("❌ 请求超时（服务器响应太慢）")

except ConnectionError:
    print("❌ 网络连接失败（请检查网络）")

except requests.exceptions.HTTPError as e:
    print(f"❌ HTTP 错误: {e}")

except RequestException as e:
    print(f"❌ 请求失败: {e}")
```

### 重试机制

```python
import time
from requests.exceptions import RequestException

def request_with_retry(session, url, max_retries=3, delay=1, **kwargs):
    """带重试的请求函数"""
    for attempt in range(1, max_retries + 1):
        try:
            response = session.get(url, timeout=5, **kwargs)
            response.raise_for_status()
            return response
        except RequestException as e:
            print(f"第 {attempt} 次尝试失败: {e}")
            if attempt < max_retries:
                time.sleep(delay * attempt)  # 递增等待时间
            else:
                print("❌ 所有重试均失败")
                raise
```

---

## 8. 完整示例：模拟登录 + 查询课程

```python
import requests
from requests.exceptions import RequestException

class SEUCourseClient:
    """东南大学选课系统客户端（模拟）"""

    def __init__(self):
        self.session = requests.Session()
        self.base_url = "https://选课系统"
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/120.0.0.0 Safari/537.36",
            "Referer": f"{self.base_url}/login"
        })
        self.logged_in = False

    def login(self, username: str, password: str) -> bool:
        """模拟登录"""
        login_url = f"{self.base_url}/api/login"
        login_data = {
            "username": username,
            "password": password
        }

        try:
            response = self.session.post(
                login_url,
                data=login_data,
                timeout=10
            )
            result = response.json()

            if result.get("code") == 200:
                self.logged_in = True
                print("✅ 登录成功")
                return True
            else:
                print(f"❌ 登录失败: {result.get('message')}")
                return False

        except RequestException as e:
            print(f"❌ 登录请求异常: {e}")
            return False

    def get_courses(self, page: int = 1, size: int = 20) -> list:
        """查询可选课程"""
        if not self.logged_in:
            print("❌ 请先登录")
            return []

        course_url = f"{self.base_url}/api/courses"
        params = {"page": page, "size": size}

        try:
            response = self.session.get(
                course_url,
                params=params,
                timeout=10
            )
            result = response.json()

            if result.get("code") == 200:
                courses = result["data"]["rows"]
                print(f"✅ 获取到 {len(courses)} 门课程")
                return courses
            else:
                print(f"❌ 查询失败: {result.get('message')}")
                return []

        except RequestException as e:
            print(f"❌ 查询请求异常: {e}")
            return []

    def select_course(self, course_id: str) -> bool:
        """选课"""
        if not self.logged_in:
            print("❌ 请先登录")
            return False

        select_url = f"{self.base_url}/api/select"
        data = {"courseId": course_id}

        try:
            response = self.session.post(
                select_url,
                data=data,
                timeout=10
            )
            result = response.json()

            if result.get("code") == 200:
                print(f"✅ 选课成功！课程ID: {course_id}")
                return True
            else:
                print(f"❌ 选课失败: {result.get('message')}")
                return False

        except RequestException as e:
            print(f"❌ 选课请求异常: {e}")
            return False

    def close(self):
        """关闭会话"""
        self.session.close()


# 使用示例
if __name__ == "__main__":
    client = SEUCourseClient()

    # 登录
    if client.login("2024xxxx", "your_password"):
        # 查询课程
        courses = client.get_courses(page=1)
        for course in courses:
            print(f"  - {course['name']} | {course['teacher']} | 余量: {course['remain']}")

        # 选课
        client.select_course("12345")

    client.close()
```

---

## 9. 🔬 动手练习

### 练习 1：发送 GET 请求

```python
# 使用 requests 请求一个公开 API
# 推荐：https://api.github.com/users/（获取 GitHub 用户信息）
import requests

# 1. 发送 GET 请求到 https://api.github.com/users/octocat
# 2. 打印状态码
# 3. 打印响应中的 name、bio、public_repos 字段
# 4. 如果请求失败，捕获异常并打印错误信息
```

### 练习 2：使用 Session 模拟登录流程

```python
# 找一个有登录功能的网站（或使用测试站点）
# 1. 创建 Session 对象
# 2. 设置合适的请求头
# 3. 发送登录请求（使用正确的参数名）
# 4. 登录后发送一个需要认证的请求
# 5. 验证 Cookie 是否被自动管理
```

### 练习 3：带重试机制的请求

```python
# 修改上面的 request_with_retry 函数
# 1. 增加对不同异常类型的区分处理
# 2. 添加最大重试次数限制
# 3. 每次重试间隔时间递增（1s, 2s, 4s...）
# 4. 测试对一个不存在的 URL 发起请求，观察重试行为
```

---

## 📌 核心要点

1. **`pip install requests`** — 安装 requests 库
2. **`requests.get(url, params=)`** — 发送 GET 请求
3. **`requests.post(url, data=/json=)`** — 发送 POST 请求
4. **`requests.Session()`** — ⭐ 自动管理 Cookie，抢课脚本的核心
5. **`session.headers.update()`** — 设置全局请求头，模拟真实浏览器
6. **`response.json()`** — 解析 JSON 格式的响应数据
7. **`response.status_code`** — 检查 HTTP 状态码
8. **`try/except` 处理异常** — 必须处理 `Timeout`、`ConnectionError` 等
9. **设置 `timeout`** — 避免请求卡死
10. **抢课脚本 = Session + 正确请求头 + 异常处理**

---

> **下一步**：学习 [`05-接口分析与复现.md`](05-接口分析与复现.md) 掌握如何从抓包结果中提取接口信息并复现

# 🍪 Cookie 与 Session 机制详解

> 学习目标：理解登录状态是如何保持的，以及如何在脚本中模拟登录状态

---

## 1. 为什么需要 Cookie 和 Session？

HTTP 协议是**无状态**的，意思是服务器不会记住你之前的操作。每次请求都是独立的。

```
第一次请求：  "我是用户 A，我要登录"
服务器：     "好的，验证通过"  ← 但服务器不会记住你

第二次请求：  "我要选课"
服务器：     "你是谁？请先登录"  ← 又忘了你是谁
```

为了解决这个问题，引入了 **Cookie + Session** 机制。

---

## 2. Session（会话）

**Session** 是保存在服务器端的一段数据，用于标识一个用户会话。

### 工作原理

```
1. 用户登录成功
2. 服务器创建一个 Session（存储在服务器内存/数据库中）
3. 服务器给这个 Session 分配一个唯一 ID（Session ID）
4. 服务器通过 Set-Cookie 把 Session ID 发给浏览器
```

### 服务器端的 Session 存储

```
Session 存储结构（简化）：
{
  "ABC123XYZ": {           ← Session ID
    "userId": "2024xxxx",
    "username": "张三",
    "loginTime": "2024-01-01 10:00:00",
    "role": "student"
  },
  "DEF456UVW": {           ← 另一个用户的 Session
    "userId": "2024yyyy",
    "username": "李四",
    ...
  }
}
```

---

## 3. Cookie（小饼干）

**Cookie** 是保存在浏览器端的少量数据，每次请求浏览器会自动携带。

### 登录成功后的 Cookie 交互

```
服务器 → 浏览器（登录成功响应）：
  Set-Cookie: JSESSIONID=ABC123XYZ; Path=/; HttpOnly; Secure

浏览器 → 服务器（后续每次请求）：
  Cookie: JSESSIONID=ABC123XYZ
```

### Cookie 的重要属性

| 属性 | 说明 | 示例 |
|------|------|------|
| `Name` | Cookie 名称 | `JSESSIONID` |
| `Value` | Cookie 值 | `ABC123XYZ` |
| `Domain` | 生效域名 | `.seu.edu.cn` |
| `Path` | 生效路径 | `/` |
| `Expires` | 过期时间 | `Session`（关闭浏览器失效） |
| `HttpOnly` | 禁止 JavaScript 读取 | 防止 XSS 攻击 |
| `Secure` | 仅 HTTPS 传输 | 更安全 |

---

## 4. 完整的登录状态流程

```
┌─────────┐                    ┌──────────┐
│ 浏览器   │                    │  服务器   │
└────┬────┘                    └────┬─────┘
     │                              │
     │  1. GET /login               │
     │  (无 Cookie)                 │
     │─────────────────────────────>│
     │                              │
     │  2. 返回登录页面             │
     │  (含验证码图片)              │
     │<─────────────────────────────│
     │                              │
     │  3. POST /login/doLogin      │
     │  Body: username+password     │
     │  (无 Cookie)                 │
     │─────────────────────────────>│
     │                              │
     │  4. 验证通过！               │
     │  创建 Session: ABC123        │
     │  Set-Cookie: JSESSIONID=ABC123│
     │<─────────────────────────────│
     │                              │
     │  5. 浏览器保存 Cookie        │
     │                              │
     │  6. GET /course/list         │
     │  Cookie: JSESSIONID=ABC123   │
     │─────────────────────────────>│
     │                              │
     │  7. 服务器根据 Session ID    │
     │  识别用户身份，返回课程列表  │
     │<─────────────────────────────│
     │                              │
     │  8. POST /course/select      │
     │  Cookie: JSESSIONID=ABC123   │
     │  Body: courseId=12345        │
     │─────────────────────────────>│
     │                              │
     │  9. 验证身份，执行选课       │
     │  返回选课结果                │
     │<─────────────────────────────│
     └                              ┘
```

---

## 5. Token 认证（另一种常见方式）

除了 Session-Cookie，很多现代系统使用 **Token** 认证。

### Token 认证流程

```
1. 登录成功 → 服务器返回一个 Token（一串加密字符串）
2. 浏览器将 Token 保存在 localStorage 或内存中
3. 后续请求在 Header 中携带：
   Authorization: Bearer <token>
```

### Cookie vs Token

| 特性 | Cookie + Session | Token |
|------|-----------------|-------|
| 存储位置 | 服务器端 | 客户端 |
| 扩展性 | 需要共享 Session 存储 | 天然支持分布式 |
| 安全性 | HttpOnly 防 XSS | 需防范 XSS |
| 选课系统 | 高校常用 | 较少见 |

---

## 6. 在 Python 中模拟 Cookie

### 使用 requests.Session()

```python
import requests

# 创建一个 Session 对象（自动保存 Cookie）
session = requests.Session()

# 第一次请求（登录）
login_data = {
    "username": "2024xxxx",
    "password": "your_password"
}
response = session.post("https://选课系统/login", data=login_data)

# 查看服务器返回的 Cookie
print(session.cookies.get_dict())
# 输出: {'JSESSIONID': 'ABC123XYZ'}

# 后续请求自动携带 Cookie
response2 = session.get("https://选课系统/course/list")
# 无需手动处理 Cookie，Session 自动管理
```

### 手动设置 Cookie

```python
# 方式一：从响应中提取
cookies = response.cookies

# 方式二：手动设置
session.cookies.set("JSESSIONID", "ABC123XYZ")

# 方式三：直接设置请求头
session.headers.update({
    "Cookie": "JSESSIONID=ABC123XYZ"
})
```

---

## 7. 🔬 动手练习

### 练习 1：观察 Cookie

1. 打开浏览器，按 `F12` → Application（应用）面板
2. 左侧找到 **Cookies**，选择当前网站
3. 观察有哪些 Cookie，它们的 Name、Value、Domain 等属性
4. 登录一个网站后，再观察 Cookie 的变化

### 练习 2：验证 Cookie 的作用

1. 登录一个网站
2. 在 Application 面板中删除该网站的 Cookie
3. 刷新页面，观察是否被登出
4. 这验证了 Cookie 对维持登录状态的重要性

---

## 📌 核心要点

1. **Cookie 是浏览器端的身份凭证，每次请求自动携带**
2. **Session 是服务器端的用户数据存储**
3. **登录成功 = 服务器创建 Session + 浏览器保存 Cookie**
4. **`requests.Session()` 可以自动管理 Cookie**
5. **没有 Cookie 的请求，服务器会认为你是未登录用户**
6. **抢课脚本的核心就是正确维护登录后的 Cookie**

---

> **下一步**：学习 [`03-抓包分析指南.md`](03-抓包分析指南.md) 掌握 F12 抓包技能

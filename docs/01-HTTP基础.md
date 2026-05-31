# 📡 HTTP 协议基础

> 学习目标：理解浏览器与服务器之间的通信方式，为后续抓包分析打下基础

---

## 1. 什么是 HTTP？

**HTTP**（HyperText Transfer Protocol，超文本传输协议）是浏览器和服务器之间通信的"语言"。当你在选课系统中点击"登录"按钮时：

```
你点击登录
    ↓
浏览器  ──── HTTP 请求 ────→  服务器
         ←── HTTP 响应 ────
    ↓
页面显示登录成功/失败
```

---

## 2. HTTP 请求（Request）

一个完整的 HTTP 请求包含以下部分：

### 2.1 请求行（Request Line）

```
POST /login HTTP/1.1
```

- **方法**：`GET` / `POST` / `PUT` / `DELETE` 等
- **路径**：`/login` — 服务器上的资源地址
- **协议版本**：`HTTP/1.1`

### 2.2 请求头（Headers）

请求头携带了浏览器和客户端的元信息：

```
Host: ehall.seu.edu.cn
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) ...
Cookie: JSESSIONID=ABC123...
Content-Type: application/x-www-form-urlencoded
```

**重要请求头说明：**

| 请求头 | 作用 |
|--------|------|
| `Host` | 目标服务器域名 |
| `User-Agent` | 浏览器标识，服务器用来判断客户端类型 |
| `Cookie` | 携带登录状态信息（**最关键**） |
| `Referer` | 来源页面地址 |
| `Content-Type` | 请求体的数据格式 |
| `Authorization` | 携带 Token 令牌 |

### 2.3 请求体（Body）

`GET` 请求没有请求体，`POST` 请求的请求体常见格式：

```http
# 表单格式（Form）
Content-Type: application/x-www-form-urlencoded
# 请求体：
username=2024xxxx&password=123456&captcha=abcd

# JSON 格式
Content-Type: application/json
# 请求体：
{"username":"2024xxxx","password":"123456"}
```

---

## 3. HTTP 响应（Response）

### 3.1 状态行

```
HTTP/1.1 200 OK
```

**常见状态码：**

| 状态码 | 含义 | 说明 |
|--------|------|------|
| `200` | OK | 请求成功 |
| `301`/`302` | Redirect | 重定向，浏览器会自动跳转 |
| `400` | Bad Request | 请求参数错误 |
| `401` | Unauthorized | 未认证（未登录） |
| `403` | Forbidden | 无权限 |
| `404` | Not Found | 资源不存在 |
| `500` | Internal Server Error | 服务器内部错误 |
| `502` | Bad Gateway | 网关错误（常见于选课高峰期） |

### 3.2 响应头

```
Set-Cookie: JSESSIONID=XYZ789; Path=/; HttpOnly
Content-Type: text/html; charset=utf-8
```

### 3.3 响应体

服务器返回的实际数据，可能是：
- HTML 页面
- JSON 数据（API 接口常用）
- 图片、文件等

---

## 4. GET vs POST

| 特性 | GET | POST |
|------|-----|------|
| 用途 | 获取数据 | 提交数据 |
| 参数位置 | URL 中（?key=value） | 请求体中 |
| 安全性 | 参数暴露在 URL 中 | 相对安全 |
| 长度限制 | 有（URL 长度限制） | 无 |
| 幂等性 | 安全（多次请求结果相同） | 不安全 |
| 选课系统场景 | 查询课程列表 | 登录、提交选课 |

**GET 请求示例：**
```
GET /course/list?page=1&size=20 HTTP/1.1
```

**POST 请求示例：**
```
POST /course/select HTTP/1.1
Content-Type: application/x-www-form-urlencoded

courseId=123456&teacherId=789
```

---

## 5. Session 与 Cookie 机制

> 详见 [`02-Cookie与Session.md`](02-Cookie与Session.md)

简单理解：
- **Cookie**：保存在浏览器端的"身份凭证"
- **Session**：保存在服务器端的"会话数据"
- 登录成功后，服务器返回 `Set-Cookie`，浏览器保存后每次请求自动携带

---

## 6. 在选课系统中的实际应用

当你打开选课系统时，整个流程的 HTTP 交互大致如下：

```
1. 访问登录页面
   GET /login → 返回 HTML 页面（含验证码图片）

2. 提交登录信息
   POST /login/doLogin
   Body: username=xxx&password=xxx&captcha=xxxx
   ← 响应 Set-Cookie: JSESSIONID=xxxxx

3. 查询可选课程
   GET /course/selectable?page=1
   Cookie: JSESSIONID=xxxxx
   ← 响应 JSON 格式的课程列表

4. 提交选课
   POST /course/select
   Cookie: JSESSIONID=xxxxx
   Body: courseId=12345
   ← 响应 选课结果（成功/失败/已满）
```

---

## 7. 🔬 动手练习

### 练习 1：观察 HTTP 请求

1. 打开任意网站（如 `www.baidu.com`）
2. 按 `F12` 打开开发者工具
3. 切换到 **Network（网络）** 面板
4. 刷新页面，观察所有请求
5. 点击任意一个请求，查看：
   - Request Headers（请求头）
   - Response Headers（响应头）
   - Response Body（响应体）

### 练习 2：区分 GET 和 POST

1. 找一个有登录功能的网站
2. 打开 Network 面板，勾选 **Preserve log**（保留日志）
3. 执行一次登录操作
4. 找到登录的 POST 请求，查看其请求体和响应

---

## 📌 核心要点

1. **HTTP 是浏览器和服务器通信的基础协议**
2. **请求 = 请求行 + 请求头 + 请求体**
3. **响应 = 状态行 + 响应头 + 响应体**
4. **Cookie 是维持登录状态的关键**
5. **选课系统的每个操作都对应一个 HTTP 请求**
6. **抢课脚本的本质 = 自动发送这些 HTTP 请求**

---

> **下一步**：学习 [`02-Cookie与Session.md`](02-Cookie与Session.md) 理解登录状态的保持机制

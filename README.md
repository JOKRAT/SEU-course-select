# 🎯 SEU 抢课脚本 — 完整学习与开发指南

> 东南大学 · 选课系统自动化项目  
> 目标：从零基础到独立完成抢课脚本开发

---

## 📋 项目概述

本项目旨在帮助你建立一套完整的 **Web 系统分析与自动化开发能力**，最终实现东南大学选课系统的自动化操作，包括：

- ✅ 自动登录
- ✅ 查询课程信息
- ✅ 监控课程余量
- ✅ 自动提交选课请求
- ✅ 高并发抢课策略

---

## 🧭 学习路线（建议顺序）

```
阶段一：基础储备
  ├── 1. Python 基础语法
  ├── 2. HTTP 协议核心概念
  ├── 3. Cookie / Session / Token 机制
  └── 4. 浏览器开发者工具（F12）使用

阶段二：抓包分析
  ├── 5. Network 面板详解
  ├── 6. 登录流程抓包分析
  ├── 7. 选课流程抓包分析
  └── 8. 接口参数逆向

阶段三：代码实现
  ├── 9. Python requests 库
  ├── 10. 接口复现与测试
  ├── 11. Playwright 浏览器自动化
  └── 12. 完整登录 + 选课脚本

阶段四：性能优化
  ├── 13. 并发编程（线程池 / asyncio）
  ├── 14. 验证码处理（如需要）
  ├── 15. 异常处理与重试机制
  └── 16. 防封禁策略

阶段五：项目完善
  └── 17. 完整项目打包与部署
```

---

## 📁 项目文件结构

```
SEU抢课脚本设计/
├── README.md                 # 本文件 — 项目总览
├── docs/
│   ├── 01-HTTP基础.md        # HTTP 协议核心知识
│   ├── 02-Cookie与Session.md # 认证机制详解
│   ├── 03-抓包分析指南.md    # F12 Network 面板使用
│   ├── 04-requests库.md      # Python 网络请求库
│   ├── 05-接口分析与复现.md  # 核心接口逆向方法
│   ├── 06-Playwright入门.md  # 浏览器自动化工具
│   ├── 07-并发编程.md        # 线程池与异步编程
│   └── 08-验证码处理.md      # 常见验证码解决方案
├── src/                      # 源代码目录（后续开发）
│   ├── login.py              # 登录模块
│   ├── course_query.py       # 课程查询模块
│   ├── course_select.py      # 选课模块
│   ├── monitor.py            # 余量监控模块
│   └── main.py               # 主入口
├── captures/                 # 抓包数据保存目录
└── requirements.txt          # Python 依赖
```

---

## 🚀 快速开始

### 环境准备

```bash
# 1. 安装 Python（推荐 3.10+）
# 下载地址：https://www.python.org/downloads/

# 2. 验证安装
python --version

# 3. 安装依赖
pip install requests playwright pillow
playwright install
```

### 学习顺序

请按照 `docs/` 目录下的文档编号顺序依次学习。每个文档都包含：
- 核心概念讲解
- 实际操作步骤
- 配套练习任务
- 常见问题解答

---

## ⚠️ 重要提醒

1. **合法合规使用**：本脚本仅用于学习和技术研究，请勿在选课高峰期对服务器造成过大压力
2. **数据安全**：请勿将你的学号、密码等敏感信息上传到公开仓库
3. **循序渐进**：不要急于写代码，抓包分析能力决定了项目的成败
4. **系统兼容**：不同学期的选课系统可能有变化，需要重新分析接口

---

## 📚 推荐学习资源

| 资源 | 说明 |
|------|------|
| [Python 官方文档](https://docs.python.org/zh-cn/3/) | Python 标准库参考 |
| [requests 文档](https://requests.readthedocs.io/) | Python requests 库官方文档 |
| [Playwright 文档](https://playwright.dev/python/) | 浏览器自动化框架 |
| [MDN HTTP 教程](https://developer.mozilla.org/zh-CN/docs/Web/HTTP) | HTTP 协议详解 |

---

> **下一阶段**：请从 [`docs/01-HTTP基础.md`](docs/01-HTTP基础.md) 开始学习

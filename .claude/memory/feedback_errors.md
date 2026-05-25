---
name: avoid-common-errors
description: 谷友项目中常犯的 10 类错误及修复方法
metadata:
  type: feedback
---

每次开发前必须检查 docs/ERROR_LOG.md 中的检查清单。

核心坑：
1. UUID 必须 uuid.UUID() 转换后再查询
2. 字典 key 用英文，别用中文
3. Streamlit 目录别叫 pages/
4. asyncio.run() 别放 Streamlit 顶层
5. bcrypt 别升级到 5.x

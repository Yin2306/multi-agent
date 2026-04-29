# API 参考

## POST /execute

请求体：

```json
{
  "task": {
    "type": "code_review",
    "data": {
      "files": {
        "demo.py": "def add(a, b):\n    return a + b\n"
      }
    }
  }
}
```

返回值为协调中心统一封装后的 JSON 结果。

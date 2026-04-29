# 部署指南

## 本地运行

```bash
pip install -r requirements.txt
python main.py
```

## 启动 API

```bash
uvicorn main:app --reload
```

## 接入真实模型

在 `config.yaml` 中填写：

- `ai.provider`
- `ai.api_key`
- `ai.model`

然后重新启动服务。

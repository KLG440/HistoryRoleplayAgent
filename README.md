# 🎭 历史人物 · 角色扮演 Agent

高中历史教学用 AI 角色 Agent：学生直接与历史人物对话（商鞅 / 王安石 / 张居正），
在角色扮演中理解变法考点。Streamlit，架构与 CyberEnglishAI 同源。

## 功能

- 🎭 多人物切换（商鞅/王安石/张居正），各自独立对话 + 严格知识边界
- 🧑‍🏫 `【史官】` 前缀切出角色讲教材考点
- 🔊 语音朗读（浏览器本地合成，零成本）
- 📋 课堂工具：对话记录 (.md) / 课堂任务单 (.docx) / 全部提问记录 (.md)
- 💾 问答落盘 `data/qa_log.jsonl`
- 💰 费用控制：用量记账 + 每日预算上限（仅对付费模型）
- 🔌 **多模型提供方（M6）**：
  | 提供方 | 费用 | 说明 |
  |---|---|---|
  | DeepSeek `deepseek-chat` | 约 ¥0.0005/次 | 质量最好，课堂首选 |
  | 智谱 `glm-4.7-flash` | **免费** | 200K 上下文；质量略降；需 ZHIPU_API_KEY |
  | 本地 Ollama `qwen2.5:3b` | 免费离线 | 仅本机运行时可选，约 20s/次 |

## 配置智谱免费模型

1. 注册 [bigmodel.cn](https://bigmodel.cn) → 控制台 → API Keys → 新建，复制 key
2. 在 `C:\Users\佳\ShangYangAgent\.env` 加一行：
   ```
   ZHIPU_API_KEY=你的key
   ```
3. 刷新页面，侧边栏「模型与预算」里选「智谱 GLM-4.7-Flash」
4. 若提示模型不存在，把 `app.py` 里 `glm-4.7-flash` 改成 `glm-4-flash-250414` 再试

## 部署到 Streamlit Cloud（方案 B）

- GitHub 仓库：可用 Contents API 上传（本网络 git push 常被墙）
- Secrets 配置：`DEEPSEEK_API_KEY` 和/或 `ZHIPU_API_KEY`（TOML 格式）
- 云端自动隐藏本地 Ollama 选项
- **务必加访问密码**，公开链接会被陌生人消耗额度

## 启动

```bash
streamlit run app.py --server.port 8502
```

Python 需装 `streamlit`、`openai`、`python-docx`（Hermes venv 已具备）。

## 结构

```
ShangYangAgent/
├── app.py          # 界面：多人物/对话/语音/导出/计费/多提供方
├── personas.py     # 人物库：系统提示词 + 任务单内容
├── records.py      # 问答落盘 + Markdown 导出 + Word 任务单
├── usage.py        # 用量计费 + 每日预算
├── voice.py        # 语音朗读（Web Speech API）
├── prompt.py       # 兼容层
├── test_m1/m3/m4.py
├── data/           # qa_log.jsonl / usage.json / 任务单预览
└── README.md
```

## 注意事项

- 语音需真实点击按钮触发（浏览器自动播放策略）
- 多实例同占 8502 端口会显示旧代码：`netstat -ano | findstr 8502` 排查
- 智谱免费模型有并发/频率限制，全班同时狂问可能限流

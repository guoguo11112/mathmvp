# 数学学习助手（Streamlit）

最小可部署版本（适用于 Streamlit Community Cloud）。

## 在线部署步骤（Streamlit Community Cloud）

1. 新建 GitHub 仓库，把本目录的三个文件上传：
   - `app.py`（主应用文件）
   - `requirements.txt`
   - `.gitignore`（可选，但强烈建议保留）

2. 进入 https://share.streamlit.io/ （或 https://streamlit.io/cloud 入口）
   - 点击 **New app** → 选你的仓库和分支。
   - **Main file path** 填写 `app.py`（如果你改名用别的主文件名，就填对应的路径）。
   - 点击 **Deploy**。

3. 配置 Secrets（不要把密钥写进代码/仓库）
   - 在已部署应用的页面右上角 **⋮ → Settings → Secrets**：
     ```toml
     DEEPSEEK_API_KEY = "你的密钥"
     DEEPSEEK_API_BASE = "https://api.deepseek.com/v1"
     ```
   - 保存后应用会自动重启。

## 本地运行（可选）
```bash
pip install -r requirements.txt
# 在 .env（本地）写入你的密钥（不要提交到仓库）：
# DEEPSEEK_API_KEY=sk-xxxxxxxx
# DEEPSEEK_API_BASE=https://api.deepseek.com/v1
streamlit run app.py
```

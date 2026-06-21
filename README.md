# 🎬 AI直播内容助手

帮中小商家 5 分钟生成专业直播话术的 Streamlit 应用。

## 功能

### 🎬 话术生成（Tab1）
- 输入商品名称、价格、卖点、目标人群
- 选择直播时长、场景、话术风格
- 调用 AI API 生成结构化直播话术
- 支持下载为 TXT 文件

### 📊 直播复盘报告（Tab2）
- 表单录入直播基础数据（转化率自动计算）
- 填写弹幕关键词、用户反馈、高频问题
- 话术自评 + 优化需求选择
- AI 生成数据概览、转化漏斗、情绪分析、问题诊断、优化建议
- 复盘报告摘要卡片 + TXT 下载

### 🎬 高光片段剪辑（Tab3）
- 录入直播录像时长、高光时段标注、弹幕高峰数据
- 设置片段数量、时长、竖屏/横屏输出格式
- AI 生成高光时间轴、剪辑详情、分发建议、优先级排序
- 支持 TXT 下载

## 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# 启动应用
streamlit run app.py
```

浏览器会自动打开 `http://localhost:8501`。

## API 配置

默认使用 **DeepSeek**（OpenAI 兼容接口），也支持切换至 OpenAI。

### DeepSeek（推荐）

1. 前往 [platform.deepseek.com](https://platform.deepseek.com) 注册并创建 API Key
2. 在侧边栏选择 **DeepSeek**，粘贴 API Key
3. 推荐模型：`deepseek-chat`（通用）/ `deepseek-reasoner`（复杂推理）

或通过环境变量配置：

```bash
# Windows PowerShell
$env:DEEPSEEK_API_KEY="sk-你的密钥"
streamlit run app.py

# Linux / macOS
export DEEPSEEK_API_KEY="sk-你的密钥"
streamlit run app.py
```

### OpenAI

1. 侧边栏切换 **OpenAI**
2. 输入 OpenAI API Key，或设置环境变量 `OPENAI_API_KEY`

## 使用说明

1. 在侧边栏选择 API 提供商、模型并输入 Key
2. 在对应 Tab 填写信息并点击生成
3. 查看结果，可下载 TXT 文件

## 输出结构（Tab1 话术）

- 开场话术（欢迎 + 热场 + 引出商品）
- 产品介绍（痛点切入 + 卖点讲解 + 场景化描述 + 价格锚点）
- 促单话术（紧迫感 + 信任背书 + 行动指令）
- 互动技巧（引导点赞评论）
- 收尾话术（回顾 + 下场预告 + 感谢）

## 部署到 Gitee

### 1. 上传代码

1. 在 [Gitee 私人令牌](https://gitee.com/profile/personal_access_tokens) 创建令牌（需 `projects` 权限）
2. 在项目目录执行：

```powershell
$env:GITEE_TOKEN="你的令牌"
.\upload-gitee.ps1
```

脚本会自动创建仓库 `ai-live-script-generator` 并推送代码。

### 2. 生成在线 Demo 链接

Gitee 代码仓库本身不提供 Streamlit 运行环境，需使用 **Gitee AI 应用引擎**（免费 CPU 部署）：

1. 打开 [Gitee AI 应用引擎](https://ai.gitee.com/solutions/app-engine)
2. 点击 **新建应用引擎**
3. 选择 **Streamlit**，关联 Gitee 仓库 `你的用户名/ai-live-script-generator`
4. 入口文件填写 `app.py`，确认 `requirements.txt` 已包含依赖
5. 部署完成后获得公网链接，格式类似：`https://ai.gitee.com/app/你的用户名/应用名`

在线 Demo 使用时，访客需在侧边栏自行填写 DeepSeek 或 OpenAI API Key。

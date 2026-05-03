# B站视频内容提取工具

输入 B 站视频链接，一键下载纯视频、完整音频、AI 分离的人声与背景音乐。

## 快速开始

### 前置要求

| 依赖 | 最低版本 | 安装方式 |
|------|---------|---------|
| Python | 3.11+ | https://www.python.org/downloads/ |
| FFmpeg | 最新 | `winget install Gyan.FFmpeg` |
| Node.js | 18+ | https://nodejs.org/ |
| npm | 9+ | 随 Node.js 安装 |

### 1. 安装后端依赖

```powershell
# 创建虚拟环境
python -m venv venv
.\venv\Scripts\activate

# 安装 Python 依赖
pip install --upgrade pip
pip install -r requirements.txt
```

> **首次运行 Demucs** 会自动下载约 3GB 的 AI 模型权重，请耐心等待。后续运行使用本地缓存。

### 2. 安装前端依赖

```powershell
cd frontend
npm install
cd ..
```

### 3. 启动服务

**方式一：使用启动脚本（推荐）**

```powershell
.\scripts\start.bat
```

**方式二：手动启动**

```powershell
# 终端 1 — 后端
.\venv\Scripts\activate
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000 --reload

# 终端 2 — 前端
cd frontend
npm run dev
```

### 4. 访问应用

打开浏览器访问 `http://localhost:5173`

后端 API 文档：`http://localhost:8000/docs`

---

## 项目结构

```
bilibili-extractor/
├── backend/
│   ├── main.py              # FastAPI 入口 + API 端点
│   ├── config.py            # 路径配置
│   ├── crawler.py           # yt-dlp 封装（B站信息提取 & 下载）
│   ├── processor.py         # ffmpeg 处理 + Demucs 音轨分离
│   └── task_manager.py      # 异步任务管理 + 状态持久化
├── frontend/
│   ├── src/
│   │   ├── App.tsx          # 主页面组件
│   │   ├── main.tsx         # React 入口
│   │   ├── components/      # UI 组件
│   │   ├── hooks/           # 自定义 Hooks
│   │   ├── services/        # API 调用封装
│   │   ├── types/           # TypeScript 类型定义
│   │   └── styles/          # 样式文件
│   ├── netlify.toml         # Netlify 部署配置
│   ├── vite.config.ts       # Vite 构建配置
│   └── package.json
├── scripts/
│   └── start.bat            # Windows 一键启动
├── requirements.txt         # Python 依赖
└── README.md
```

---

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | Vite 6 + React 19 + TypeScript + Ant Design 5 |
| 后端 | FastAPI + Uvicorn (async) |
| 爬虫 | yt-dlp（B 站视频流提取） |
| 音视频处理 | FFmpeg |
| 音轨分离 | Demucs v4 (htdemucs) — Meta 开源 AI 模型 |

---

## Netlify 部署

### 前端部署到 Netlify

1. 将整个项目推送到 Git 仓库（GitHub/GitLab）
2. 在 Netlify 新建站点，连接仓库
3. 构建配置：
   - **Base directory**: `frontend`（让 Netlify 在 frontend 目录下执行构建）
   - **Build command**: `npm ci && npm run build`
   - **Publish directory**: `dist`
4. 在 Netlify 站点设置中添加环境变量：
   - `VITE_API_URL` → 你的后端地址（如 `https://your-backend.onrender.com`）

### 后端部署建议

Netlify Serverless Functions 不支持长时间运行的 Python 进程（最大 10s/50s），
且无法安装 PyTorch、Demucs 等大型依赖，因此后端需单独部署：

| 平台 | 免费额度 | 适合场景 |
|------|---------|---------|
| Railway | $5/月额度 | 推荐，支持持久化存储 |
| Render | 免费实例 | 需要唤醒，适合个人使用 |
| Fly.io | 3 个免费 VM | 需要绑定信用卡 |
| 自备 VPS | 按需 | 阿里云/腾讯云等 |

> **Python 3.13 兼容性**: 本项目已适配 Python 3.13，所有依赖均支持该版本。

---

## API 端点

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/health` | 健康检查 |
| POST | `/api/info` | 获取视频信息 |
| POST | `/api/download` | 开始处理任务 |
| GET | `/api/status/{task_id}` | 查询任务进度 |
| GET | `/api/files/{task_id}` | 列出产物文件 |
| GET | `/api/file/{task_id}/{filename}` | 下载文件 |

---

## 注意事项

- 首次使用 Demucs 需下载约 3GB 模型权重
- 音频分离耗时较长（3 分钟视频约 2-5 分钟，取决于 CPU）
- 任务产物 30 分钟未访问会自动清理
- 本项目仅供个人学习研究使用

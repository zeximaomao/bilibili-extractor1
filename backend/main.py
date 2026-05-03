"""FastAPI 后端主入口。"""

import asyncio
import logging
import os
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

from config import DOWNLOAD_ROOT, ensure_dirs
from crawler import get_video_info as _get_info
from task_manager import task_manager

# Windows 上 asyncio 默认事件循环不支持子进程，需切换到 ProactorEventLoop
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


# ── Pydantic 模型 ───────────────────────────────────────

class InfoRequest(BaseModel):
    url: str


class DownloadRequest(BaseModel):
    url: str
    task_id: str = ""
    quality: str = Field(default="1080P", description="下载画质")
    save_path: str = Field(default="", description="自定义保存路径（可选）")
    options: dict = Field(
        default_factory=lambda: {
            "silent_video": True,
            "full_audio": True,
            "vocals": False,
            "instrumental": False,
        }
    )


# ── 生命周期 ────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """启动时确保目录存在，注册后台清理任务。"""
    ensure_dirs()
    # 启动后台定时清理
    app.state.cleanup_task = asyncio.create_task(task_manager.cleanup_idle())
    yield
    app.state.cleanup_task.cancel()
    try:
        await app.state.cleanup_task
    except asyncio.CancelledError:
        pass


# ── FastAPI 应用 ────────────────────────────────────────

app = FastAPI(
    title="Bilibili Extractor API",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — 允许所有来源（Netlify 前端 + 本地开发）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── API 端点 ────────────────────────────────────────────

@app.get("/api/health")
async def health_check():
    return {"status": "ok", "active_tasks": task_manager.active_count}


@app.post("/api/info")
async def get_video_info(req: InfoRequest):
    """获取视频元数据并创建任务。"""
    ts = task_manager.create(req.url)
    # 后台异步获取信息
    asyncio.create_task(_fetch_info_async(ts.task_id, req.url))
    return {"task_id": ts.task_id, "state": ts.state, "message": ts.message}


async def _fetch_info_async(task_id: str, url: str):
    """后台异步获取视频信息（不下载）。"""
    state = task_manager._tasks.get(task_id)
    if not state:
        return
    try:
        info = _get_info(url)
        state.info = info
        state.state = "completed"
        state.progress = 100
        state.message = "获取成功"
        state.step = ""
        state._save()
    except Exception as e:
        logger.exception(f"info fetch failed: {e}")
        state.state = "failed"
        state.error = str(e)[:500]
        state.message = f"失败: {e}"
        state._save()


@app.post("/api/download")
async def start_download(req: DownloadRequest):
    """开始处理视频下载与音轨分离。"""
    ts = task_manager.start_processing(
        req.task_id or "", req.url, req.quality, req.options, req.save_path,
    )
    return {"task_id": ts.task_id, "message": "任务已提交"}


@app.get("/api/status/{task_id}")
async def get_status(task_id: str):
    """查询任务进度。"""
    result = task_manager.get(task_id)
    if result is None:
        raise HTTPException(status_code=404, detail="任务不存在")
    return JSONResponse(content=result)


@app.get("/api/files/{task_id}")
async def list_files(task_id: str):
    """列出任务的所有产物文件。"""
    result = task_manager.get(task_id)
    if result is None:
        raise HTTPException(status_code=404, detail="任务不存在")
    if result.get("files"):
        return result["files"]
    raise HTTPException(status_code=400, detail="该任务尚无产出文件")


@app.get("/api/file/{task_id}/{filename}")
async def download_file(task_id: str, filename: str):
    """下载单个文件。"""
    result = task_manager.get(task_id)
    if not result or not result.get("files"):
        raise HTTPException(status_code=404, detail="任务不存在或无产出")

    file_dir = DOWNLOAD_ROOT / task_id
    filepath = file_dir / filename

    if not filepath.exists():
        raise HTTPException(status_code=404, detail="文件不存在")

    return FileResponse(
        path=str(filepath),
        filename=filename,
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ── 启动入口 ────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")

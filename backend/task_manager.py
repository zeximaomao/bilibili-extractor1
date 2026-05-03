"""异步任务管理器：创建、追踪、清理下载任务。"""

import asyncio
import json
import logging
import shutil
import time
import uuid
from pathlib import Path
from typing import Any

from config import DOWNLOAD_ROOT, TEMP_ROOT, CLEANUP_AFTER_SECONDS, ensure_dirs
from crawler import get_video_info, download_files
from processor import process_task

logger = logging.getLogger(__name__)


def _safe_rmtree(path: Path):
    """跨平台安全删除目录，Windows 上处理文件锁定重试。"""
    if not path.exists():
        return
    for attempt in range(3):
        try:
            shutil.rmtree(path, ignore_errors=True)
            return
        except PermissionError:
            logger.warning(f"文件被占用，重试删除 {path} (第{attempt + 1}次)")
            time.sleep(0.5)
    shutil.rmtree(path, ignore_errors=True)


class TaskState:
    def __init__(self, task_id: str):
        self.task_id = task_id
        self.state: str = "pending"
        self.step: str = ""
        self.progress: int = 0
        self.message: str = ""
        self.info: dict | None = None
        self.files: list[dict[str, Any]] = []
        self.error: str = ""
        self.created_at = time.time()
        self._meta_path = DOWNLOAD_ROOT / f"{task_id}.meta"

    def _save(self):
        try:
            data = {
                "task_id": self.task_id,
                "state": self.state,
                "step": self.step,
                "progress": self.progress,
                "message": self.message,
                "info": self.info,
                "files": self.files,
                "error": self.error,
                "created_at": self.created_at,
            }
            self._meta_path.parent.mkdir(parents=True, exist_ok=True)
            self._meta_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        except Exception as e:
            logger.warning(f"保存任务元数据失败: {e}")


class TaskManager:
    """单例模式管理所有异步任务。"""

    def __new__(cls):
        if not hasattr(cls, "_instance"):
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        ensure_dirs()
        self._tasks: dict[str, TaskState] = {}
        # 从磁盘恢复未完成的任务
        self._recover_tasks()

    def _recover_tasks(self):
        """启动时恢复尚未完成的任务。"""
        if not DOWNLOAD_ROOT.exists():
            return
        for f in DOWNLOAD_ROOT.glob("*.meta"):
            try:
                data = json.loads(f.read_text("utf-8"))
                ts = TaskState(data["task_id"])
                ts.state = data.get("state", "failed")
                ts.step = data.get("step", "")
                ts.progress = data.get("progress", 0)
                ts.message = data.get("message", "")
                ts.info = data.get("info")
                ts.files = data.get("files", [])
                ts.error = data.get("error", "")
                ts.created_at = data.get("created_at", time.time())
                self._tasks[ts.task_id] = ts
            except Exception:
                pass

    @property
    def active_count(self) -> int:
        return sum(1 for t in self._tasks.values() if t.state in ("pending", "processing"))

    def create(self, url: str) -> TaskState:
        """为视频信息获取创建任务。"""
        task_id = str(uuid.uuid4())[:8]
        state = TaskState(task_id)
        state.state = "fetching"
        state.step = "fetching_info"
        state.message = "正在获取视频信息..."
        self._tasks[task_id] = state
        return state

    def start_processing(self, task_id: str, url: str, quality: str, options: dict, save_path: str = "") -> TaskState:
        """开始下载 + 处理。如果不存在则创建新任务。"""
        if task_id not in self._tasks:
            task_id = str(uuid.uuid4())[:8]
            self._tasks[task_id] = TaskState(task_id)

        state = self._tasks[task_id]
        state.state = "pending"
        state.step = "downloading"
        state.message = "准备中..."
        state.files = []
        state.error = ""
        state.created_at = time.time()
        state._save()

        # 在后台启动处理协程
        asyncio.create_task(
            self._run_pipeline(task_id, url, quality, options, save_path)
        )
        return state

    async def _run_pipeline(self, task_id: str, url: str, quality: str, options: dict, save_path: str = ""):
        """完整流水线：获取信息 → 下载 → 处理。"""
        state = self._tasks.get(task_id)
        if not state:
            return

        try:
            # ── Step 1: 获取视频信息 ──
            state.state = "fetching"
            state.step = "fetching_info"
            state.progress = 20
            state.message = "正在获取视频信息..."
            state._save()

            info = get_video_info(url)
            state.info = info
            state.progress = 50
            state._save()

            # ── Step 2: 下载音视频 ──
            state.step = "downloading"
            state.message = "正在下载视频和音频流..."
            state.progress = 60
            state._save()

            temp_dir = TEMP_ROOT / task_id
            temp_dir.mkdir(parents=True, exist_ok=True)
            dl_files = download_files(url, str(temp_dir), quality)

            if not dl_files:
                raise RuntimeError("yt-dlp 未能成功下载任何文件流")

            if "video" not in dl_files:
                raise RuntimeError("未能获取视频流，请检查画质选项或网络连接")

            state.progress = 75
            state._save()

            # ── Step 3: 按选项处理 ──
            state.step = "processing"
            state.message = "正在生成您需要的文件..."
            state.progress = 80
            state._save()

            output_dir = DOWNLOAD_ROOT / task_id
            output_dir.mkdir(parents=True, exist_ok=True)

            def progress_cb(pct: int):
                state.progress = min(98, pct)
                state._save()

            produced = await process_task(dl_files, str(output_dir), options, progress_cb)

            # 清理下载的临时文件（TEMP_ROOT 下的内容），释放磁盘空间
            _safe_rmtree(TEMP_ROOT / task_id)

            # ── Step 4: 构建产物列表 ──
            final_files: list[dict[str, Any]] = []
            for filename, filepath in produced.items():
                size = Path(filepath).stat().st_size
                ftype = "video" if filename.endswith(".mp4") else "audio"
                final_files.append({
                    "filename": filename,
                    "size_bytes": size,
                    "size_human": _human_size(size),
                    "type": ftype,
                    "filepath": filepath,
                })

            # ── Step 5: 复制到用户指定路径（可选） ──
            if save_path:
                target_dir = Path(save_path)
                target_dir.mkdir(parents=True, exist_ok=True)
                copied = 0
                for item in final_files:
                    src = Path(item["filepath"])
                    dst = target_dir / src.name
                    shutil.copy2(src, dst)
                    copied += 1
                    logger.info(f"已复制 {src.name} → {target_dir}")
                state.message = f"全部完成！已保存 {copied} 个文件到 {target_dir}"

            state.state = "completed"
            state.step = ""
            state.progress = 100
            state.message = "全部完成！"
            state.files = final_files
            state._save()
            logger.info(f"任务 {task_id} 已完成，产出 {len(final_files)} 个文件")

        except Exception as e:
            logger.exception(f"任务 {task_id} 失败")
            state.state = "failed"
            state.error = str(e)[:500]
            state.message = f"失败: {e}"
            state._save()
            await self._cleanup_task(task_id)

    async def _cleanup_task(self, task_id: str):
        """清理任务临时文件。"""
        for p in [DOWNLOAD_ROOT / task_id, TEMP_ROOT / task_id]:
            _safe_rmtree(p)

    def get(self, task_id: str) -> dict[str, Any] | None:
        ts = self._tasks.get(task_id)
        if not ts:
            return None
        result = {
            "task_id": ts.task_id,
            "state": ts.state,
            "step": ts.step,
            "progress": ts.progress,
            "message": ts.message,
        }
        if ts.info is not None:
            result["info"] = ts.info
        if ts.files:
            result["files"] = [{"filename": f["filename"], "size_bytes": f["size_bytes"],
                                "size_human": f["size_human"], "type": f["type"]} for f in ts.files]
        if ts.error:
            result["error"] = ts.error
        return result

    async def cleanup_idle(self):
        """定时清理超过阈值的空闲任务。"""
        while True:
            await asyncio.sleep(300)
            now = time.time()
            to_remove = []
            for tid, ts in self._tasks.items():
                if ts.state in ("completed", "failed") and (now - ts.created_at) > CLEANUP_AFTER_SECONDS:
                    to_remove.append(tid)
            for tid in to_remove:
                await self._cleanup_task(tid)
                self._tasks.pop(tid, None)


def _human_size(nbytes: int) -> str:
    for unit in ["B", "KB", "MB", "GB"]:
        if nbytes < 1024:
            return f"{nbytes:.1f} {unit}"
        nbytes /= 1024
    return f"{nbytes:.1f} TB"


# 全局单例
task_manager = TaskManager()

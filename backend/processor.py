"""音视频处理：合并、分离人声/伴奏、格式转换。"""

import asyncio
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


async def _run_ffmpeg(cmd: list[str]) -> None:
    """执行 ffmpeg 命令并检查返回码。"""
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    _, stderr = await proc.communicate()
    if proc.returncode != 0:
        msg = stderr.decode("utf-8", errors="replace").strip()
        logger.error(f"ffmpeg failed: {msg[:300]}")
        raise RuntimeError(f"ffmpeg 操作失败: {msg[:200]}")


def ffmpeg_path() -> str:
    """查找 FFmpeg 可执行文件。"""
    import shutil
    path = shutil.which("ffmpeg") or shutil.which("ffmpeg.exe")
    if path:
        return path
    project_dir = Path(__file__).resolve().parent.parent
    portable = project_dir / "bin" / "ffmpeg.exe"
    if portable.exists():
        return str(portable)
    raise RuntimeError(
        "未找到 ffmpeg，请确保已安装 FFmpeg 并将其加入 PATH。\n"
        "Windows: winget install Gyan.FFmpeg"
    )


# ── 基础操作 ──────────────────────────────────────────

async def merge_video(video_file: str, audio_file: str, output_path: str) -> None:
    """将无声视频与音频合并为带声音的 MP4。"""
    ff = ffmpeg_path()
    await _run_ffmpeg([ff, "-i", video_file, "-i", audio_file,
                       "-c:v", "copy", "-c:a", "aac", "-shortest", "-y", output_path])


async def remove_audio_track(input_path: str, output_path: str) -> None:
    """去除音轨，生成纯视频画面。"""
    ff = ffmpeg_path()
    await _run_ffmpeg([ff, "-i", input_path, "-c:v", "copy", "-an", "-y", output_path])


async def wav_to_mp3(wav_path: str, mp3_path: str) -> None:
    """WAV → MP3（libmp3lame）。"""
    ff = ffmpeg_path()
    await _run_ffmpeg([ff, "-i", wav_path, "-codec:a", "libmp3lame",
                       "-qscale:a", "2", "-y", mp3_path])


async def audio_to_wav(audio_file: str, wav_output: str) -> None:
    """任意音频 → WAV（Demucs 输入要求）。"""
    ff = ffmpeg_path()
    await _run_ffmpeg([ff, "-i", audio_file, "-ar", "44100", "-ac", "2",
                       "-sample_fmt", "s16", "-y", wav_output])


# ── Demucs 音轨分离 ──────────────────────────────────

async def separate_demucs(wav_path: str, task_dir: str, progress_cb) -> dict[str, str]:
    """
    使用 Demucs htdemucs 模型分离人声与背景音乐。
    返回声道路径: {"vocals": ..., "drums": ..., "bass": ..., "other": ...}
    """
    from demucs.api import Separator
    from demucs.wav import save_audio
    import torch  # noqa: F401 — 确保 CPU-only GPU 检测通过

    separator = Separator(
        model="htdemucs",
        device="cpu",
        shifts=1,
        overlap=0.25,
        split=True,
        segment_width=1,
    )

    logger.info("正在加载 Demucs 模型（首次需下载约 3GB，后续本地缓存）...")
    progress_cb(0)
    separator.load_model()
    progress_cb(10)

    logger.info(f"开始音频分离: {Path(wav_path).name}")
    tracks = separator.separate_audio_file(wav_path)
    progress_cb(50)

    out_dir = Path(task_dir)
    stem_names = ["vocals", "drums", "bass", "other"]
    result: dict[str, str] = {}

    for i, name in enumerate(stem_names):
        if name in tracks:
            out = str(out_dir / f"stem_{name}.wav")
            save_audio(tracks[name].cpu(), out, samplerate=44100)
            result[name] = out
        progress_cb(50 + int(30 * (i + 1) / len(stem_names)))

    return result


async def combine_stems_for_instrumental(stems: dict[str, str], output_wav: str) -> None:
    """将 drums + bass + other 叠加混合为背景音乐伴奏。"""
    ff = ffmpeg_path()
    inputs: list[str] = []
    filter_chain = ""
    offset = 0

    for stem_name in ["drums", "bass", "other"]:
        if stem_name not in stems:
            continue
        inputs.extend(["-i", stems[stem_name]])
        filter_chain += f"[{offset}:a]"
        offset += 1

    if offset == 0:
        raise RuntimeError("没有可用的背景音声部")

    filter_chain += f"amix=inputs={offset}:duration=longest[out]"
    await _run_ffmpeg([ff] + inputs + ["-map", "[out]", "-y", output_wav])


# ── 总调度 ────────────────────────────────────────────

async def process_task(
    dl_files: dict[str, str],
    task_dir: str,
    options: dict,
    progress_cb,
) -> dict[str, str]:
    """
    按选项生成最终产物，通过 progress_cb 报告进度。
    """
    produced: dict[str, str] = {}
    out_dir = Path(task_dir)

    # Step 1: 合并音视频
    merged = str(out_dir / "merged.mp4")
    progress_cb(5)
    await merge_video(dl_files["video"], dl_files["audio"], merged)
    progress_cb(20)

    # Step 2: 静音视频
    if options.get("silent_video"):
        out = str(out_dir / "video_silent.mp4")
        await remove_audio_track(merged, out)
        produced["video_silent.mp4"] = out
        progress_cb(30)

    # Step 3: 完整音频
    if options.get("full_audio"):
        out = str(out_dir / "audio_full.mp3")
        await wav_to_mp3(dl_files["audio"], out)
        produced["audio_full.mp3"] = out
        progress_cb(50)

    # Step 4: Demucs 音轨分离
    if options.get("vocals") or options.get("instrumental"):
        progress_cb(55)

        wav_input = str(out_dir / "input_sep.wav")
        await audio_to_wav(dl_files["audio"], wav_input)
        progress_cb(60)

        stems = await separate_demucs(wav_input, task_dir, progress_cb)

        if options.get("vocals") and "vocals" in stems:
            out = str(out_dir / "audio_vocals.mp3")
            await wav_to_mp3(stems["vocals"], out)
            produced["audio_vocals.mp3"] = out
            progress_cb(78)

        if options.get("instrumental"):
            inst_wav = str(out_dir / "instrumental_mix.wav")
            await combine_stems_for_instrumental(stems, inst_wav)
            out = str(out_dir / "audio_instrumental.mp3")
            await wav_to_mp3(inst_wav, out)
            produced["audio_instrumental.mp3"] = out
            progress_cb(95)

    progress_cb(100)
    return produced

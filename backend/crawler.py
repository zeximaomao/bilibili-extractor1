"""yt-dlp 封装：B 站视频信息提取与流地址获取。"""

from pathlib import Path
from typing import Any

import yt_dlp


USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)

HTTP_HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Origin": "https://www.bilibili.com",
}

YDL_OPTS: dict[str, Any] = {
    "quiet": True,
    "no_warnings": True,
    "user_agent": USER_AGENT,
    "http_headers": HTTP_HEADERS,
    "retries": 5,
    "fragment_retries": 5,
    "extract_flat": False,
}


def get_video_info(url: str) -> dict[str, Any]:
    """获取视频元数据，不下载任何文件。"""
    with yt_dlp.YoutubeDL(YDL_OPTS) as ydl:
        info = ydl.extract_info(url, download=False)

    formats = info.get("formats")
    qualities: set[str] = set()
    if formats:
        for f in formats:
            q = f.get("height")
            if isinstance(q, int):
                qualities.add(f"{q}P")

    return {
        "title": info.get("title") or "",
        "uploader": info.get("uploader") or info.get("creator") or "",
        "duration": info.get("duration", 0),
        "thumbnail": info.get("thumbnail") or "",
        "webpage_url": info.get("webpage_url") or url,
        "view_count": info.get("view_count", 0),
        "upload_date": _format_date(info.get("upload_date")),
        "available_qualities": sorted(set(qualities), reverse=True),
    }


def download_files(url: str, output_dir: str, quality: str = "1080P") -> dict[str, str]:
    """
    使用 yt-dlp 将音视频分别下载到指定目录。
    返回: {"video": video_file_path, "audio": audio_file_path}
    """
    out = Path(output_dir)
    # 画质映射
    height_map = {"4K": 2160, "1080P+": 1080, "1080P": 1080, "720P": 720, "480P": 480, "360P": 360}
    target_h = height_map.get(quality, 1080)
    video_fmt = f"bestvideo[ext=mp4][height<={target_h}]"

    video_file = str(out / "video_tmp.mp4")
    opts_video = {
        **YDL_OPTS,
        "format": video_fmt,
        "outtmpl": video_file,
    }
    try:
        with yt_dlp.YoutubeDL(opts_video) as ydl:
            ydl.download([url])
    except Exception:
        pass

    audio_file = str(out / "audio_tmp.m4a")
    opts_audio = {
        **YDL_OPTS,
        "format": "bestaudio[ext=m4a]/bestaudio",
        "outtmpl": audio_file,
    }
    try:
        with yt_dlp.YoutubeDL(opts_audio) as ydl:
            ydl.download([url])
    except Exception:
        pass

    # 验证文件是否存在
    result: dict[str, str] = {}
    vf, af = Path(video_file), Path(audio_file)
    if vf.exists() and vf.stat().st_size > 0:
        result["video"] = video_file
    if af.exists() and af.stat().st_size > 0:
        result["audio"] = audio_file

    return result


def _format_date(date_str: str | None) -> str:
    if not date_str:
        return ""
    if len(date_str) == 8:
        return f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:8]}"
    return date_str

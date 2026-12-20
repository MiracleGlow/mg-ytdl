import os
import re
import shutil
import time
import uuid
from pathlib import Path
from typing import Any

from flask import Flask, jsonify, render_template, request, send_file

try:
    import yt_dlp
except ImportError:
    yt_dlp = None

# ===============================================================
# Configuration (configurable via environment variables)
# ===============================================================
BASE_DIR = Path(__file__).resolve().parent
DOWNLOAD_DIR = Path(os.environ.get("DOWNLOAD_DIR", BASE_DIR / "downloads"))
DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

FILE_TTL_SECONDS = int(os.environ.get("FILE_TTL_SECONDS", 7200))  # 2 hours

LANG_MAP = {
    "default": None,
    "id": "id",
    "en": "en",
    "ja": "ja",
    "ko": "ko",
    "es": "es",
    "fr": "fr",
    "de": "de",
}

VIDEO_CODEC_LABELS = {
    "auto": "Otomatis",
    "h264": "H.264 + AAC",
    "vp9": "VP9",
    "av1": "AV1",
}

AUDIO_CODEC_LABELS = {
    "auto": "Otomatis (Original)",
    "opus": "OPUS (Original)",
    "mp3": "MP3 (192 kbps)",
    "m4a": "M4A / AAC",
}

ALLOWED_CONTAINERS = {"mkv", "mp4", "webm"}
ALLOWED_RESOLUTIONS = {"best", "2160", "1440", "1080", "720", "480", "360", "240", "144"}

# Simple in-memory map: file_id -> {"path": Path, "download_name": str, "created_at": float}
FILES: dict[str, dict[str, Any]] = {}

app = Flask(__name__)


# ===============================================================
# Helpers
# ===============================================================
def has_ffmpeg() -> bool:
    return shutil.which("ffmpeg") is not None


def cleanup_old_files() -> None:
    """Remove expired downloaded files so the server disk stays clean."""
    now = time.time()
    expired_ids = [
        fid for fid, meta in FILES.items() if now - meta["created_at"] > FILE_TTL_SECONDS
    ]
    for fid in expired_ids:
        meta = FILES.pop(fid, None)
        if meta and meta["path"].exists():
            try:
                meta["path"].unlink()
            except OSError:
                pass

    # Clean orphan files in DOWNLOAD_DIR older than TTL
    for entry in DOWNLOAD_DIR.iterdir():
        if entry.is_file():
            try:
                if now - entry.stat().st_mtime > FILE_TTL_SECONDS:
                    entry.unlink()
            except OSError:
                pass


def remove_uid_files(uid: str) -> None:
    prefix = f"{uid}_"
    for entry in DOWNLOAD_DIR.iterdir():
        if entry.name.startswith(prefix) and entry.is_file():
            try:
                entry.unlink()
            except OSError:
                pass


def find_uid_file(uid: str) -> Path | None:
    prefix = f"{uid}_"
    candidates = [
        entry
        for entry in DOWNLOAD_DIR.iterdir()
        if entry.name.startswith(prefix) and entry.is_file() and not entry.name.endswith(".part")
    ]
    if not candidates:
        return None
    # Prefer the newest/largest file if multiple exist
    candidates.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return candidates[0]


def format_size(num_bytes: int | float | None) -> str:
    if not num_bytes or num_bytes <= 0:
        return "-"
    units = ["B", "KB", "MB", "GB"]
    size = float(num_bytes)
    for unit in units:
        if size < 1024 or unit == units[-1]:
            return f"{size:.2f} {unit}" if unit != "B" else f"{int(size)} B"
        size /= 1024
    return f"{size:.2f} GB"


def format_duration(seconds: int | float | None) -> str:
    if seconds is None or seconds < 0:
        return "-"
    total = int(seconds)
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


def clean_codec_name(codec: str | None) -> str:
    if not codec or codec == "none":
        return "-"
    c = codec.lower()
    if c.startswith("avc1") or c.startswith("h264"):
        return "H.264"
    if c.startswith("av01"):
        return "AV1"
    if c.startswith("vp9") or c.startswith("vp09"):
        return "VP9"
    if c.startswith("vp8"):
        return "VP8"
    if c.startswith("mp4a"):
        return "AAC"
    if "opus" in c:
        return "OPUS"
    if "mp3" in c:
        return "MP3"
    if "vorbis" in c:
        return "Vorbis"
    if "flac" in c:
        return "FLAC"
    return codec


def sanitize_filename(name: str) -> str:
    cleaned = re.sub(r'[\\/*?:"<>|]', "_", name).strip()
    return cleaned or "download"


def is_valid_url(url: str) -> bool:
    return bool(re.match(r"^https?://[^\s]+$", url))


def extract_media_details(info: dict[str, Any], file_path: Path, mode: str) -> dict[str, Any]:
    req_formats = info.get("requested_formats") or []
    vcodec = info.get("vcodec")
    acodec = info.get("acodec")
    width = info.get("width")
    height = info.get("height")
    fps = info.get("fps")
    abr = info.get("abr")
    audio_lang = info.get("language")

    if req_formats:
        for fmt in req_formats:
            if fmt.get("vcodec") and fmt.get("vcodec") != "none":
                vcodec = fmt.get("vcodec")
                width = fmt.get("width") or width
                height = fmt.get("height") or height
                fps = fmt.get("fps") or fps
            if fmt.get("acodec") and fmt.get("acodec") != "none":
                acodec = fmt.get("acodec")
                abr = fmt.get("abr") or abr
                audio_lang = fmt.get("language") or audio_lang

    if mode == "audio":
        vcodec = None
        if file_path.suffix.lower() == ".mp3":
            acodec = "mp3"
            abr = 192

    resolution = "-"
    if mode == "video" and width and height:
        resolution = f"{width}x{height}"
    elif mode == "video" and height:
        resolution = f"{height}p"
    elif mode == "audio":
        resolution = "Audio Only"

    file_size = file_path.stat().st_size if file_path.exists() else info.get("filesize")

    return {
        "title": info.get("title") or file_path.stem,
        "filename": file_path.name.split("_", 1)[1] if "_" in file_path.name else file_path.name,
        "mode": mode,
        "ext": file_path.suffix.lstrip(".").lower() or info.get("ext") or "-",
        "vcodec": clean_codec_name(vcodec) if mode == "video" else "-",
        "acodec": clean_codec_name(acodec),
        "resolution": resolution,
        "fps": round(fps) if fps else None,
        "abr": f"{round(abr)} kbps" if abr else None,
        "duration": format_duration(info.get("duration")),
        "size": format_size(file_size),
        "language": audio_lang or "-",
    }


def build_format_strings(
    mode: str,
    codec: str,
    resolution: str,
    audio_lang: str,
) -> tuple[str, str]:
    """Return (primary_format, fallback_auto_format)."""
    res_filter = "" if resolution == "best" else f"[height<={resolution}]"
    lang_code = LANG_MAP.get(audio_lang)
    audio_filter = "" if lang_code is None else f"[language={lang_code}]"

    if mode == "audio":
        fallback = f"ba{audio_filter}/ba/bestaudio"
        if codec == "opus":
            primary = f"ba[acodec=opus]{audio_filter}/ba[acodec=opus]"
        elif codec == "m4a":
            primary = f"ba[acodec^=mp4a]{audio_filter}/ba[ext=m4a]{audio_filter}/ba[acodec^=mp4a]/ba[ext=m4a]"
        elif codec == "mp3":
            primary = fallback
        else:
            primary = fallback
        return primary, fallback

    # Video mode
    fallback = f"bv*{res_filter}+ba{audio_filter}/bv*{res_filter}+ba/bv*+ba/b"
    if codec == "h264":
        primary = (
            f"bv*[vcodec^=avc1][ext=mp4]{res_filter}+ba[acodec^=mp4a]{audio_filter}/"
            f"bv*[vcodec^=avc1]{res_filter}+ba{audio_filter}/"
            f"bv*[vcodec^=avc1]{res_filter}+ba"
        )
    elif codec == "vp9":
        primary = (
            f"bv*[vcodec^=vp9][ext=webm]{res_filter}+ba{audio_filter}/"
            f"bv*[vcodec^=vp9]{res_filter}+ba{audio_filter}/"
            f"bv*[vcodec^=vp9]{res_filter}+ba"
        )
    elif codec == "av1":
        primary = (
            f"bv*[vcodec^=av01][ext=webm]{res_filter}+ba{audio_filter}/"
            f"bv*[vcodec^=av01]{res_filter}+ba{audio_filter}/"
            f"bv*[vcodec^=av01]{res_filter}+ba"
        )
    else:
        primary = fallback

    return primary, fallback


def build_ydl_opts(
    outtmpl: str,
    fmt: str,
    mode: str,
    codec: str,
    container: str,
    use_postprocessor: bool,
) -> dict[str, Any]:
    opts: dict[str, Any] = {
        "outtmpl": outtmpl,
        "format": fmt,
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "noplaylist": True,
    }

    if mode == "video":
        opts["merge_output_format"] = container
        opts["audio_multistreams"] = True
    elif mode == "audio" and codec == "mp3" and use_postprocessor:
        opts["postprocessors"] = [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }
        ]

    return opts


def run_yt_dlp(url: str, ydl_opts: dict[str, Any]) -> tuple[dict[str, Any], Path | None]:
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        if not info:
            raise RuntimeError("Informasi video tidak ditemukan.")
        file_path = Path(ydl.prepare_filename(info))
        return info, file_path


def matches_requested_codec(mode: str, requested_codec: str, details: dict[str, Any]) -> bool:
    if requested_codec == "auto":
        return True
    if mode == "audio":
        ac = details["acodec"].lower()
        if requested_codec == "opus":
            return "opus" in ac
        if requested_codec == "m4a":
            return "aac" in ac or details["ext"] == "m4a"
        if requested_codec == "mp3":
            return "mp3" in ac or details["ext"] == "mp3"
    else:
        vc = details["vcodec"].lower()
        if requested_codec == "h264":
            return "h.264" in vc
        if requested_codec == "vp9":
            return "vp9" in vc
        if requested_codec == "av1":
            return "av1" in vc
    return True


# ===============================================================
# Routes
# ===============================================================
@app.route("/")
def index():
    return render_template("index.html", ffmpeg_available=has_ffmpeg())


@app.route("/privacy")
def privacy():
    ttl_hours = round(FILE_TTL_SECONDS / 3600, 1)
    if ttl_hours.is_integer():
        ttl_hours = int(ttl_hours)
    return render_template("privacy.html", ttl_hours=ttl_hours)


@app.route("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "yt_dlp": yt_dlp is not None,
        "ffmpeg": has_ffmpeg(),
    })


@app.route("/api/download", methods=["POST"])
def api_download():
    if yt_dlp is None:
        return jsonify({
            "ok": False,
            "error": "Library yt-dlp belum terinstall. Jalankan: pip install -r requirements.txt",
        }), 500

    cleanup_old_files()

    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()
    mode = (data.get("mode") or "video").strip().lower()
    codec = (data.get("codec") or "auto").strip().lower()
    container = (data.get("container") or "mkv").strip().lower()
    resolution = (data.get("resolution") or "best").strip().lower()
    audio_lang = (data.get("audio_lang") or "default").strip().lower()

    if not url or not is_valid_url(url):
        return jsonify({"ok": False, "error": "URL tidak valid. Masukkan URL http/https yang benar."}), 400

    if mode not in {"video", "audio"}:
        mode = "video"

    if mode == "video":
        if codec not in VIDEO_CODEC_LABELS:
            codec = "auto"
        if container not in ALLOWED_CONTAINERS:
            container = "mkv"
        if resolution not in ALLOWED_RESOLUTIONS:
            resolution = "best"
        requested_label = VIDEO_CODEC_LABELS[codec]
    else:
        if codec not in AUDIO_CODEC_LABELS:
            codec = "auto"
        requested_label = AUDIO_CODEC_LABELS[codec]

    if audio_lang not in LANG_MAP:
        audio_lang = "default"

    uid = str(uuid.uuid4())
    outtmpl = str(DOWNLOAD_DIR / f"{uid}_%(title).120s.%(ext)s")

    primary_fmt, fallback_fmt = build_format_strings(mode, codec, resolution, audio_lang)
    ffmpeg_ok = has_ffmpeg()

    fallback_used = False
    fallback_notice = None
    info = None
    file_path: Path | None = None

    # Special case: MP3 requires ffmpeg; if unavailable, fall back to auto original audio
    use_mp3_postprocessor = mode == "audio" and codec == "mp3"
    if use_mp3_postprocessor and not ffmpeg_ok:
        use_mp3_postprocessor = False
        fallback_used = True
        fallback_notice = (
            "FFmpeg tidak ditemukan di server, sehingga konversi MP3 tidak tersedia "
            "dan otomatis diganti ke codec audio original terbaik yang tersedia."
        )
        primary_fmt = fallback_fmt

    try:
        # Attempt 1: requested codec/format
        try:
            ydl_opts = build_ydl_opts(
                outtmpl=outtmpl,
                fmt=primary_fmt,
                mode=mode,
                codec=codec,
                container=container,
                use_postprocessor=use_mp3_postprocessor,
            )
            info, file_path = run_yt_dlp(url, ydl_opts)
        except yt_dlp.utils.DownloadError as first_err:
            # Attempt 2: fallback to auto if requested codec/format was not auto
            if codec == "auto" and not use_mp3_postprocessor:
                raise first_err

            remove_uid_files(uid)
            fallback_used = True
            # Use mkv on video fallback if webm was requested to avoid container/codec mismatch
            fallback_container = "mkv" if (mode == "video" and container == "webm") else container

            ydl_opts = build_ydl_opts(
                outtmpl=outtmpl,
                fmt=fallback_fmt,
                mode=mode,
                codec="auto",
                container=fallback_container,
                use_postprocessor=False,
            )
            info, file_path = run_yt_dlp(url, ydl_opts)

        # Locate final output file (postprocessors/mergers may change extension)
        if mode == "audio" and codec == "mp3" and use_mp3_postprocessor and file_path:
            mp3_candidate = file_path.with_suffix(".mp3")
            if mp3_candidate.exists():
                file_path = mp3_candidate

        if not file_path or not file_path.exists():
            # Check container suffix for merged video
            if mode == "video" and file_path:
                merged_candidate = file_path.with_suffix(f".{container}")
                if merged_candidate.exists():
                    file_path = merged_candidate
            if not file_path or not file_path.exists():
                file_path = find_uid_file(uid)

        if not file_path or not file_path.exists():
            return jsonify({"ok": False, "error": "File hasil download tidak ditemukan di server."}), 500

        details = extract_media_details(info, file_path, mode)

        # Build concise fallback notice if codec changed
        actual_codec_desc = (
            f"{details['vcodec']} + {details['acodec']}" if mode == "video" else details["acodec"]
        )
        if not fallback_used and not matches_requested_codec(mode, codec, details):
            fallback_used = True

        if fallback_used and not fallback_notice:
            fallback_notice = (
                f"Codec {requested_label} tidak tersedia, otomatis diganti ke yang tersedia "
                f"({actual_codec_desc}, .{details['ext']})."
            )

        clean_name = sanitize_filename(details["filename"])
        if not clean_name.lower().endswith(f".{details['ext']}") and details["ext"] != "-":
            clean_name = f"{clean_name}.{details['ext']}"

        FILES[uid] = {
            "path": file_path,
            "download_name": clean_name,
            "created_at": time.time(),
        }

        return jsonify({
            "ok": True,
            "file_id": uid,
            "download_url": f"/api/file/{uid}",
            "message": "Download selesai." if not fallback_used else "Download selesai dengan fallback otomatis.",
            "fallback": fallback_used,
            "fallback_notice": fallback_notice,
            "details": details,
        })

    except yt_dlp.utils.DownloadError as e:
        remove_uid_files(uid)
        return jsonify({"ok": False, "error": f"Gagal mengunduh: {str(e)}"}), 400
    except Exception as e:
        remove_uid_files(uid)
        return jsonify({"ok": False, "error": f"Terjadi kesalahan: {str(e)}"}), 500


@app.route("/api/file/<file_id>")
def download_file(file_id: str):
    meta = FILES.get(file_id)
    if not meta:
        return jsonify({"ok": False, "error": "File tidak ditemukan atau sudah kedaluwarsa."}), 404

    file_path: Path = meta["path"]
    if not file_path.exists():
        FILES.pop(file_id, None)
        return jsonify({"ok": False, "error": "File sudah tidak ada di server."}), 404

    return send_file(
        file_path,
        as_attachment=True,
        download_name=meta["download_name"],
    )


if __name__ == "__main__":
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(host=host, port=port, debug=debug)

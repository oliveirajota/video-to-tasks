#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


VIDEO_EXTS = {".mp4", ".mov", ".webm", ".mkv", ".m4v", ".avi"}
AUDIO_EXTS = {".wav"}
FRAME_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
TRANSCRIPT_SUFFIXES = [
    ".transcript.vtt",
    ".transcript.srt",
    ".transcript.md",
    ".transcript.txt",
    "_transcript.vtt",
    "_transcript.srt",
    "_transcript.md",
    "_transcript.txt",
    ".vtt",
    ".srt",
    ".md",
    ".txt",
]
INTENT_PATTERNS = [
    "this",
    "here",
    "click",
    "button",
    "field",
    "problem",
    "wrong",
    "expected",
    "should",
    "error",
    "reload",
    "refresh",
    "save",
    "after",
    "before",
    "change",
    "missing",
    "does not",
    "doesn't",
    "instead",
]
TIMESTAMP_RE = re.compile(
    r"(?P<h>\d{1,2}:)?(?P<m>\d{1,2}):(?P<s>\d{2})(?:[.,](?P<ms>\d{1,3}))?"
)
VTT_RANGE_RE = re.compile(
    r"(?P<start>(?:\d{1,2}:)?\d{2}:\d{2}[.,]\d{3})\s+-->\s+"
    r"(?P<end>(?:\d{1,2}:)?\d{2}:\d{2}[.,]\d{3})"
)
TAG_RE = re.compile(r"<[^>]+>")
LOCAL_TRANSCRIPT_EXTS = [".transcript.vtt", ".transcript.srt", ".transcript.md", ".vtt", ".srt", ".md", ".txt"]
TASK_ITEM_RE = re.compile(r"^\s*[-*]\s+\[(?P<state>[ xX])\]\s+(?P<title>.+?)\s*$")
FRAME_DOCS_START = "<!-- video-to-tasks-frame-docs:start -->"
FRAME_DOCS_END = "<!-- video-to-tasks-frame-docs:end -->"
RETENTION_POLICIES = {
    "final-only": "Delete processing files and keep final artifacts only.",
    "transcripts": "Keep transcripts plus final artifacts; delete source video, extracted audio, and frame extraction artifacts.",
    "transcripts-audio": "Keep transcripts, extracted audio, and final artifacts; delete source video and frame extraction artifacts.",
    "keep-all": "Keep all local processing files and final artifacts.",
}
PREFERENCES_DIR = ".video-to-tasks"
PREFERENCES_FILE = "preferences.json"
DEFAULT_PREFERENCES = {
    "schema_version": 1,
    "transcription": {
        "preferred_method": None,
    },
    "artifacts": {
        "output_language": None,
        "embed_frame_docs": None,
    },
    "jira": {
        "project": None,
        "board": None,
        "send_to_backlog": None,
        "attach_frame_images": None,
    },
    "cleanup": {
        "policy": None,
    },
}
PREFERENCE_KEYS = {
    "transcription.preferred_method": {"type": "choice", "choices": ["local-whisper", "openai", "manual"]},
    "artifacts.output_language": {"type": "string"},
    "artifacts.embed_frame_docs": {"type": "bool"},
    "jira.project": {"type": "string"},
    "jira.board": {"type": "string"},
    "jira.send_to_backlog": {"type": "bool"},
    "jira.attach_frame_images": {"type": "bool"},
    "cleanup.policy": {"type": "choice", "choices": sorted(RETENTION_POLICIES)},
}


@dataclass
class VideoItem:
    video: Path
    audio: Path
    transcript: Path | None

    def to_dict(self, repo: Path) -> dict:
        return {
            "video": rel(self.video, repo),
            "audio": rel(self.audio, repo) if self.audio.exists() else None,
            "audio_exists": self.audio.exists(),
            "transcript": rel(self.transcript, repo) if self.transcript else None,
            "transcript_exists": self.transcript is not None,
        }


def rel(path: Path | None, base: Path) -> str | None:
    if path is None:
        return None
    try:
        return str(path.relative_to(base))
    except ValueError:
        return str(path)


def workflow_dirs(repo: Path) -> tuple[Path, Path, Path]:
    root = repo / "docs" / "video-to-tasks"
    return root / "input", root / "output", root / "processed"


def ensure_dirs(repo: Path) -> tuple[Path, Path, Path]:
    input_dir, output_dir, processed_dir = workflow_dirs(repo)
    input_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)
    return input_dir, output_dir, processed_dir


def preferences_path(repo: Path) -> Path:
    return repo / PREFERENCES_DIR / PREFERENCES_FILE


def merge_defaults(defaults: dict, values: dict) -> dict:
    merged = json.loads(json.dumps(defaults))
    for key, value in values.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = merge_defaults(merged[key], value)
        else:
            merged[key] = value
    return merged


def read_preferences(repo: Path) -> tuple[dict, bool]:
    path = preferences_path(repo)
    if not path.exists():
        return json.loads(json.dumps(DEFAULT_PREFERENCES)), False
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid preferences JSON in {path}: {exc}") from exc
    if not isinstance(raw, dict):
        raise ValueError(f"Preferences file must contain a JSON object: {path}")
    return merge_defaults(DEFAULT_PREFERENCES, raw), True


def write_preferences(repo: Path, preferences: dict) -> Path:
    path = preferences_path(repo)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(preferences, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def parse_preference_value(key: str, raw_value: str):
    spec = PREFERENCE_KEYS[key]
    if raw_value.lower() in {"null", "none", ""}:
        return None
    if spec["type"] == "bool":
        lower = raw_value.lower()
        if lower in {"true", "yes", "1", "on"}:
            return True
        if lower in {"false", "no", "0", "off"}:
            return False
        raise ValueError(f"{key} expects true or false.")
    if spec["type"] == "choice":
        if raw_value not in spec["choices"]:
            choices = ", ".join(spec["choices"])
            raise ValueError(f"{key} must be one of: {choices}.")
        return raw_value
    return raw_value


def set_nested_value(values: dict, dotted_key: str, value) -> None:
    parts = dotted_key.split(".")
    target = values
    for part in parts[:-1]:
        target = target.setdefault(part, {})
    target[parts[-1]] = value


def tool_available(name: str) -> bool:
    return shutil.which(name) is not None


def find_transcript(video: Path) -> Path | None:
    for suffix in TRANSCRIPT_SUFFIXES:
        candidate = video.with_name(video.stem + suffix)
        if candidate.exists():
            return candidate
    return None


def list_videos(repo: Path) -> list[VideoItem]:
    input_dir, _, _ = ensure_dirs(repo)
    items: list[VideoItem] = []
    for candidate in sorted(input_dir.iterdir()):
        if candidate.is_file() and candidate.suffix.lower() in VIDEO_EXTS:
            items.append(
                VideoItem(
                    video=candidate,
                    audio=candidate.with_name(candidate.stem + ".wav"),
                    transcript=find_transcript(candidate),
                )
            )
    return items


def unique_target(path: Path) -> Path:
    if not path.exists():
        return path
    index = 2
    while True:
        candidate = path.with_name(f"{path.stem}-{index}{path.suffix}")
        if not candidate.exists():
            return candidate
        index += 1


def dedupe_paths(paths: list[Path]) -> list[Path]:
    seen: set[Path] = set()
    deduped: list[Path] = []
    for path in paths:
        resolved = path.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        deduped.append(path)
    return deduped


def copy_transcript_sidecars(source_video: Path, target_video: Path) -> list[Path]:
    copied: list[Path] = []
    for suffix in TRANSCRIPT_SUFFIXES:
        source = source_video.with_name(source_video.stem + suffix)
        if not source.exists():
            continue
        target = target_video.with_name(target_video.stem + suffix)
        target = unique_target(target)
        shutil.copy2(source, target)
        copied.append(target)
    return copied


def import_recording(repo: Path, source: str) -> int:
    input_dir, _, _ = ensure_dirs(repo)
    source_path = Path(source).expanduser()

    if re.match(r"^https?://", source):
        print(
            "URL import is not implemented yet. Download the recording locally, then run "
            f"`python3 scripts/video_to_tasks.py import --source <path>` or place it in {rel(input_dir, repo)}.",
            file=sys.stderr,
        )
        return 6

    if not source_path.exists():
        print(
            json.dumps(
                {
                    "imported": [],
                    "input_dir": rel(input_dir, repo),
                    "message": "Source path was not accessible. Put the recording in the input folder manually.",
                },
                indent=2,
                ensure_ascii=False,
            )
        )
        return 3

    candidates = [source_path] if source_path.is_file() else sorted(source_path.iterdir())
    imported = []
    for candidate in candidates:
        if not candidate.is_file() or candidate.suffix.lower() not in VIDEO_EXTS:
            continue
        target = unique_target(input_dir / candidate.name)
        if candidate.resolve() == target.resolve():
            target = candidate
            sidecars = []
        else:
            shutil.copy2(candidate, target)
            sidecars = copy_transcript_sidecars(candidate, target)
        imported.append(
            {
                "video": rel(target, repo),
                "transcripts": [rel(path, repo) for path in sidecars],
            }
        )

    if not imported:
        print(
            json.dumps(
                {
                    "imported": [],
                    "input_dir": rel(input_dir, repo),
                    "message": "No supported video files were found. Put recordings in the input folder manually.",
                },
                indent=2,
                ensure_ascii=False,
            )
        )
        return 4

    print(json.dumps({"imported": imported, "input_dir": rel(input_dir, repo)}, indent=2, ensure_ascii=False))
    return 0


def resolve_video(repo: Path, video_name: str) -> Path:
    input_dir, output_dir, processed_dir = ensure_dirs(repo)
    candidate = Path(video_name).expanduser()
    if candidate.is_absolute() and candidate.exists():
        return candidate
    for root in (input_dir, output_dir, processed_dir):
        direct = root / video_name
        if direct.exists():
            return direct
    return input_dir / video_name


def read_openai_key(repo: Path) -> tuple[str | None, str | None]:
    value = os.environ.get("OPENAI_API_KEY")
    if value:
        return value.strip(), "process environment"
    for candidate in (repo / ".env", repo / "backend" / ".env"):
        if not candidate.exists():
            continue
        for line in candidate.read_text(encoding="utf-8", errors="ignore").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or "=" not in stripped:
                continue
            key, raw = stripped.split("=", 1)
            if key.strip() == "OPENAI_API_KEY" and raw.strip():
                return raw.strip().strip('"').strip("'"), rel(candidate, repo)
    return None, None


def setup_env(repo: Path) -> Path:
    env_path = repo / ".env"
    if env_path.exists():
        return env_path
    example = repo / ".env.example"
    if example.exists():
        shutil.copy2(example, env_path)
    else:
        env_path.write_text(
            "# Local API keys for video-to-tasks. Do not commit this file.\n"
            "# Do not paste API keys into chat. Add them here and point the agent to this file.\n"
            "OPENAI_API_KEY=\n",
            encoding="utf-8",
        )
    return env_path


def extract_audio(video: VideoItem) -> bool:
    if video.audio.exists():
        return False
    if not tool_available("ffmpeg"):
        raise SystemExit("ffmpeg is required for audio extraction.")
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-i",
        str(video.video),
        "-vn",
        "-ac",
        "1",
        "-ar",
        "16000",
        "-c:a",
        "pcm_s16le",
        str(video.audio),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise SystemExit(f"ffmpeg audio extraction failed: {result.stderr.strip()}")
    return True


def multipart_body(fields: dict[str, str], file_field: str, file_path: Path) -> tuple[bytes, str]:
    boundary = "----video-to-tasks-boundary"
    chunks: list[bytes] = []
    for name, value in fields.items():
        chunks.extend(
            [
                f"--{boundary}\r\n".encode(),
                f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode(),
                value.encode("utf-8"),
                b"\r\n",
            ]
        )
    content_type = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
    chunks.extend(
        [
            f"--{boundary}\r\n".encode(),
            f'Content-Disposition: form-data; name="{file_field}"; filename="{file_path.name}"\r\n'.encode(),
            f"Content-Type: {content_type}\r\n\r\n".encode(),
            file_path.read_bytes(),
            b"\r\n",
            f"--{boundary}--\r\n".encode(),
        ]
    )
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


def transcribe_openai(repo: Path, video_name: str, model: str, force: bool) -> int:
    video_path = resolve_video(repo, video_name)
    if not video_path.exists():
        print(f"Video not found: {video_path}", file=sys.stderr)
        return 3
    item = VideoItem(video=video_path, audio=video_path.with_name(video_path.stem + ".wav"), transcript=find_transcript(video_path))
    if item.transcript and not force:
        print(json.dumps({"transcript_exists": rel(item.transcript, repo), "skipped": True}, indent=2))
        return 0
    extract_audio(item)
    api_key, key_source = read_openai_key(repo)
    if not api_key:
        print("OPENAI_API_KEY was not found.", file=sys.stderr)
        return 6
    body, content_type = multipart_body({"model": model, "response_format": "text"}, "file", item.audio)
    request = urllib.request.Request(
        "https://api.openai.com/v1/audio/transcriptions",
        data=body,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": content_type},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            transcript_text = response.read().decode("utf-8").strip()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        print(f"OpenAI transcription failed with HTTP {exc.code}: {detail}", file=sys.stderr)
        return 7
    transcript_path = video_path.with_name(video_path.stem + ".transcript.md")
    transcript_path.write_text(transcript_text + "\n", encoding="utf-8")
    print(json.dumps({"transcript": rel(transcript_path, repo), "openai_key_source": key_source, "model": model}, indent=2))
    return 0


def format_command_template(template: str, values: dict[str, str]) -> list[str]:
    try:
        tokens = shlex.split(template)
        return [token.format(**values) for token in tokens]
    except KeyError as exc:
        raise SystemExit(f"Unknown command-template placeholder: {exc.args[0]}") from exc
    except ValueError as exc:
        raise SystemExit(f"Invalid command template: {exc}") from exc


def find_generated_transcript(output_dir: Path, stem: str) -> Path | None:
    exact_names = [stem + suffix for suffix in LOCAL_TRANSCRIPT_EXTS]
    for name in exact_names:
        candidate = output_dir / name
        if candidate.exists() and candidate.is_file():
            return candidate
    generated = sorted(
        path
        for path in output_dir.rglob("*")
        if path.is_file() and path.suffix.lower() in {".md", ".txt", ".srt", ".vtt"}
    )
    return generated[0] if generated else None


def transcribe_local(
    repo: Path,
    video_name: str,
    provider: str,
    model: str,
    output_format: str,
    command_template: str | None,
    force: bool,
) -> int:
    if provider != "whisper":
        print(f"Unsupported local transcription provider: {provider}", file=sys.stderr)
        return 2
    video_path = resolve_video(repo, video_name)
    if not video_path.exists():
        print(f"Video not found: {video_path}", file=sys.stderr)
        return 3
    item = VideoItem(video=video_path, audio=video_path.with_name(video_path.stem + ".wav"), transcript=find_transcript(video_path))
    if item.transcript and not force:
        print(json.dumps({"transcript_exists": rel(item.transcript, repo), "skipped": True}, indent=2))
        return 0
    extract_audio(item)

    template = command_template or os.environ.get("VIDEO_TO_TASKS_WHISPER_COMMAND_TEMPLATE")
    if not template and not tool_available("whisper"):
        print(
            "Local Whisper command was not found. Install/configure Whisper outside this repo, "
            "or pass --command-template / VIDEO_TO_TASKS_WHISPER_COMMAND_TEMPLATE.",
            file=sys.stderr,
        )
        return 6

    transcript_suffix = ".transcript.md" if output_format == "txt" else f".transcript.{output_format}"
    transcript_path = video_path.with_name(video_path.stem + transcript_suffix)
    with tempfile.TemporaryDirectory(prefix="video-to-tasks-whisper-") as temp_name:
        output_dir = Path(temp_name)
        temp_transcript = output_dir / transcript_path.name
        values = {
            "audio": str(item.audio),
            "audio_dir": str(item.audio.parent),
            "output_dir": str(output_dir),
            "transcript": str(temp_transcript),
            "stem": video_path.stem,
            "model": model,
            "output_format": output_format,
        }
        if template:
            cmd = format_command_template(template, values)
        else:
            cmd = ["whisper", str(item.audio), "--model", model, "--output_dir", str(output_dir), "--output_format", output_format]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"Local Whisper transcription failed: {result.stderr.strip()}", file=sys.stderr)
            return 7
        generated = find_generated_transcript(output_dir, video_path.stem)
        if generated:
            transcript_text = generated.read_text(encoding="utf-8", errors="ignore").strip()
        else:
            transcript_text = result.stdout.strip()
        if not transcript_text:
            print("Local Whisper transcription did not produce transcript text.", file=sys.stderr)
            return 8
        transcript_path.write_text(transcript_text + "\n", encoding="utf-8")
    print(
        json.dumps(
            {"transcript": rel(transcript_path, repo), "provider": provider, "model": model, "output_format": output_format},
            indent=2,
        )
    )
    return 0


def parse_stamp(value: str) -> float:
    value = value.replace(",", ".")
    parts = value.split(":")
    if len(parts) == 3:
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    if len(parts) == 2:
        return int(parts[0]) * 60 + float(parts[1])
    return float(parts[0])


def format_stamp(seconds: float) -> str:
    total = int(round(max(0, seconds)))
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def resolve_repo_path(repo: Path, value: str | None) -> Path | None:
    if not value:
        return None
    candidate = Path(value).expanduser()
    if candidate.is_absolute():
        return candidate
    return repo / candidate


def strip_markdown_links(text: str) -> str:
    return re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)


def normalize_task_title(text: str) -> str:
    title = strip_markdown_links(text)
    title = re.sub(r"`([^`]+)`", r"\1", title)
    title = re.sub(r"\s+", " ", title).strip(" .")
    if len(title) <= 120:
        return title
    return title[:117].rstrip() + "..."


def parse_task_items(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8", errors="ignore")
    tasks: list[dict] = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        match = TASK_ITEM_RE.match(line)
        if not match:
            continue
        raw_title = match.group("title").strip()
        tasks.append(
            {
                "title": normalize_task_title(raw_title),
                "source_text": raw_title,
                "completed": match.group("state").lower() == "x",
                "line": line_number,
            }
        )
    return tasks


def extract_frame_docs_content(frames_path: Path) -> str:
    text = frames_path.read_text(encoding="utf-8", errors="ignore").strip()
    if not text:
        raise ValueError(f"Frames file is empty: {frames_path}")
    if "\n## Frames" in text:
        content = text.split("\n## Frames", 1)[1].strip()
        content = re.sub(r"^\n*", "", content)
        if content:
            return content
    return text


def build_task_frame_docs_section(repo: Path, frames_path: Path) -> str:
    content = extract_frame_docs_content(frames_path)
    return "\n".join(
        [
            "## Frame Documentation",
            "",
            "The user approved using extracted frames as task documentation.",
            f"Source frames file: `{rel(frames_path, repo)}`",
            "",
            FRAME_DOCS_START,
            content,
            FRAME_DOCS_END,
        ]
    )


def upsert_task_frame_docs(tasks_text: str, section: str) -> str:
    if FRAME_DOCS_START in tasks_text and FRAME_DOCS_END in tasks_text:
        start = tasks_text.index(FRAME_DOCS_START)
        end = tasks_text.index(FRAME_DOCS_END, start) + len(FRAME_DOCS_END)
        heading_start = tasks_text.rfind("\n## Frame Documentation", 0, start)
        if heading_start == -1:
            heading_start = start
        else:
            heading_start += 1
        updated = tasks_text[:heading_start].rstrip() + "\n\n" + section + tasks_text[end:].rstrip() + "\n"
        return updated
    return tasks_text.rstrip() + "\n\n" + section + "\n"


def apply_task_frame_docs(repo: Path, tasks_path: Path, frames_path: Path, confirm: bool) -> int:
    if not tasks_path.exists():
        print(f"Tasks file not found: {tasks_path}", file=sys.stderr)
        return 3
    if not frames_path.exists():
        print(f"Frames file not found: {frames_path}", file=sys.stderr)
        return 3
    try:
        section = build_task_frame_docs_section(repo, frames_path)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 4
    original = tasks_path.read_text(encoding="utf-8", errors="ignore")
    updated = upsert_task_frame_docs(original, section)
    changed = updated != original
    if not confirm:
        print(
            json.dumps(
                {
                    "tasks": rel(tasks_path, repo),
                    "frames": rel(frames_path, repo),
                    "would_update": changed,
                    "requires_confirm_to_write": changed,
                    "section_preview": section,
                },
                indent=2,
                ensure_ascii=False,
            )
        )
        return 0
    if changed:
        tasks_path.write_text(updated, encoding="utf-8")
    print(
        json.dumps(
            {
                "tasks": rel(tasks_path, repo),
                "frames": rel(frames_path, repo),
                "updated": changed,
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 0


def jira_issue_body(task: dict, evidence: dict[str, str | None]) -> str:
    lines = [
        "Generated from video-to-tasks output.",
        "",
        "## Source Task",
        f"- {task['source_text']}",
        f"- Source line: {task['line']}",
        "",
        "## Evidence",
    ]
    if evidence.get("video"):
        lines.append(f"- Video: `{evidence['video']}`")
    if evidence.get("requirements"):
        lines.append(f"- Requirements: `{evidence['requirements']}`")
    if evidence.get("frames"):
        lines.append(f"- Frames: `{evidence['frames']}`")
    if evidence.get("frame_image_upload"):
        lines.append(f"- Frame image upload: {evidence['frame_image_upload']}")
    if not any(evidence.values()):
        lines.append("- No evidence file paths were provided in this draft command.")
    lines.extend(
        [
            "",
            "## Acceptance Notes",
            "- Confirm the task still matches the reviewed transcript and frame evidence.",
            "- Add project-specific fields, priority, assignee, sprint, or component before creation if needed.",
        ]
    )
    return "\n".join(lines)


def collect_frame_images(repo: Path, frames_path: Path | None, video_path: Path | None, frame_images_dir: Path | None) -> list[str]:
    _, output_dir, _ = ensure_dirs(repo)
    candidates: list[Path] = []
    if frame_images_dir:
        candidates.append(frame_images_dir)
    if video_path:
        candidates.append(output_dir / f"{video_path.stem}-frames")
    if frames_path and frames_path.name.endswith("-frames.md"):
        candidates.append(frames_path.with_name(frames_path.stem))

    for directory in dedupe_paths(candidates):
        if not directory.exists() or not directory.is_dir():
            continue
        images = sorted(path for path in directory.rglob("*") if path.is_file() and path.suffix.lower() in FRAME_IMAGE_EXTS)
        if images:
            return [rel(path, repo) or str(path) for path in images]
    return []


def write_jira_drafts(
    repo: Path,
    tasks_path: Path,
    requirements_path: Path | None,
    frames_path: Path | None,
    video_path: Path | None,
    project: str | None,
    board: str | None,
    issue_type: str,
    labels: list[str],
    send_to_backlog: bool,
    output_language: str | None,
    attach_frame_images: bool,
    frame_images_dir: Path | None,
    output_stem: str | None,
) -> tuple[Path, Path, int]:
    _, output_dir, _ = ensure_dirs(repo)
    task_items = parse_task_items(tasks_path)
    if not task_items:
        raise ValueError(f"No Markdown checkbox tasks found in {tasks_path}")

    stem = output_stem or tasks_path.stem
    evidence = {
        "video": rel(video_path, repo) if video_path else None,
        "requirements": rel(requirements_path, repo) if requirements_path else None,
        "frames": rel(frames_path, repo) if frames_path else None,
        "frame_image_upload": "attach extracted frame images after final approval" if attach_frame_images else "link frame evidence only",
    }
    frame_image_paths = collect_frame_images(repo, frames_path, video_path, frame_images_dir) if attach_frame_images else []
    issues = []
    for task in task_items:
        issues.append(
            {
                "title": task["title"],
                "body": jira_issue_body(task, evidence),
                "labels": labels,
                "source_task": {
                    "text": task["source_text"],
                    "line": task["line"],
                    "completed": task["completed"],
                },
                "evidence": evidence,
                "frame_image_attachments": frame_image_paths,
            }
        )

    payload = {
        "tool": "jira",
        "source_tasks": rel(tasks_path, repo),
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "project": project,
        "board": board,
        "issue_type": issue_type,
        "send_to_backlog": send_to_backlog,
        "output_language": output_language or "same as source video/transcript",
        "attach_frame_images": attach_frame_images,
        "frame_image_paths": frame_image_paths,
        "frame_image_upload_policy": "Attach these images through Jira MCP only after the user approves issue creation and frame upload.",
        "approval_required": True,
        "creation_policy": "Create issues only after the user reviews these drafts and explicitly approves Jira MCP actions.",
        "issues": issues,
    }

    json_path = output_dir / f"{stem}-jira-issue-drafts.json"
    md_path = output_dir / f"{stem}-jira-issue-drafts.md"
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    md_lines = [
        f"# Jira Issue Drafts: {stem}",
        "",
        f"- Source tasks: `{rel(tasks_path, repo)}`",
        f"- Project: `{project or 'TBD'}`",
        f"- Board: `{board or 'TBD'}`",
        f"- Issue type: `{issue_type}`",
        f"- Send to backlog: `{str(send_to_backlog).lower()}`",
        f"- Output language: `{output_language or 'same as source video/transcript'}`",
        f"- Attach frame images: `{str(attach_frame_images).lower()}`",
        "- Approval required: `true`",
        "",
        "Review these drafts with the user before creating Jira issues through MCP.",
        "",
    ]
    if attach_frame_images:
        md_lines.extend(["## Frame Image Attachments", ""])
        if frame_image_paths:
            md_lines.extend([f"- `{path}`" for path in frame_image_paths])
        else:
            md_lines.append("- No extracted frame image files were found for attachment.")
        md_lines.extend(["", "Attach frame images through Jira MCP only after final user approval.", ""])
    md_lines.extend(["## Drafts", ""])
    for index, issue in enumerate(issues, start=1):
        md_lines.extend(
            [
                f"### {index}. {issue['title']}",
                "",
                f"- Labels: `{', '.join(issue['labels']) if issue['labels'] else 'none'}`",
                f"- Source task line: `{issue['source_task']['line']}`",
                "",
                "```text",
                issue["body"],
                "```",
                "",
            ]
        )
    md_path.write_text("\n".join(md_lines).rstrip() + "\n", encoding="utf-8")
    return json_path, md_path, len(issues)


def transcript_segments(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8", errors="ignore")
    if path.suffix.lower() == ".vtt":
        return parse_vtt(text)
    if path.suffix.lower() == ".srt":
        return parse_srt(text)
    return parse_timestamped_text(text)


def parse_vtt(text: str) -> list[dict]:
    lines = text.splitlines()
    segments: list[dict] = []
    i = 0
    while i < len(lines):
        match = VTT_RANGE_RE.search(lines[i])
        if not match:
            i += 1
            continue
        start = parse_stamp(match.group("start"))
        i += 1
        content: list[str] = []
        while i < len(lines) and lines[i].strip():
            cleaned = TAG_RE.sub("", lines[i]).strip()
            if cleaned:
                content.append(cleaned)
            i += 1
        if content:
            segments.append({"timestamp": start, "text": " ".join(content)})
        i += 1
    return segments


def parse_srt(text: str) -> list[dict]:
    normalized = text.replace(",", ".")
    blocks = re.split(r"\n\s*\n", normalized)
    segments: list[dict] = []
    for block in blocks:
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if not lines:
            continue
        time_line = next((line for line in lines if "-->" in line), "")
        if not time_line:
            continue
        start = time_line.split("-->", 1)[0].strip()
        content = [line for line in lines if line != time_line and not line.isdigit()]
        if content:
            segments.append({"timestamp": parse_stamp(start), "text": " ".join(content)})
    return segments


def parse_timestamped_text(text: str) -> list[dict]:
    segments: list[dict] = []
    fallback_time = 0.0
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        match = TIMESTAMP_RE.search(stripped)
        if match:
            stamp_text = match.group(0)
            timestamp = parse_stamp(stamp_text)
            cleaned = stripped.replace(stamp_text, "", 1).strip(" -:[]")
            segments.append({"timestamp": timestamp, "text": cleaned or stripped})
        else:
            segments.append({"timestamp": fallback_time, "text": stripped})
            fallback_time += 30.0
    return segments


def score_segment(text: str) -> int:
    lower = text.lower()
    return sum(1 for pattern in INTENT_PATTERNS if pattern in lower)


def build_frame_plan(video: Path, transcript: Path, repo: Path, max_moments: int) -> Path:
    _, output_dir, _ = ensure_dirs(repo)
    segments = transcript_segments(transcript)
    scored = [
        {
            "timestamp": segment["timestamp"],
            "timestamp_label": format_stamp(segment["timestamp"]),
            "score": score_segment(segment["text"]),
            "reason": segment["text"],
        }
        for segment in segments
    ]
    selected = [item for item in scored if item["score"] > 0]
    if not selected:
        selected = scored[:max_moments]
    selected = sorted(selected, key=lambda item: (-item["score"], item["timestamp"]))[:max_moments]
    selected = sorted(selected, key=lambda item: item["timestamp"])
    plan = {
        "video": rel(video, repo),
        "transcript": rel(transcript, repo),
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "moments": selected,
    }
    plan_path = output_dir / f"{video.stem}-frame-plan.json"
    plan_path.write_text(json.dumps(plan, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return plan_path


def extract_frames(repo: Path, video_name: str, before: float, after: float, resolution: int) -> int:
    if not tool_available("ffmpeg"):
        print("ffmpeg is required for frame extraction.", file=sys.stderr)
        return 2
    video = resolve_video(repo, video_name)
    if not video.exists():
        print(f"Video not found: {video}", file=sys.stderr)
        return 3
    _, output_dir, _ = ensure_dirs(repo)
    plan_path = output_dir / f"{video.stem}-frame-plan.json"
    if not plan_path.exists():
        transcript = find_transcript(video)
        if not transcript:
            print("Transcript is required before extracting targeted frames.", file=sys.stderr)
            return 4
        plan_path = build_frame_plan(video, transcript, repo, max_moments=12)
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    frames_dir = output_dir / f"{video.stem}-frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for index, moment in enumerate(plan.get("moments", []), start=1):
        center = float(moment["timestamp"])
        for offset, label in [(-before, "before"), (0.0, "at"), (after, "after")]:
            timestamp = max(0.0, center + offset)
            target = frames_dir / f"moment_{index:02d}_{label}_{format_stamp(timestamp).replace(':', '-')}.jpg"
            cmd = [
                "ffmpeg",
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-ss",
                f"{timestamp:.3f}",
                "-i",
                str(video),
                "-frames:v",
                "1",
                "-vf",
                f"scale={resolution}:-2",
                "-q:v",
                "4",
                str(target),
            ]
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode != 0:
                print(f"ffmpeg failed at {timestamp:.2f}s: {result.stderr.strip()}", file=sys.stderr)
                return 5
            rows.append({"path": rel(target, repo), "timestamp": timestamp, "reason": moment["reason"]})
    md_path = output_dir / f"{video.stem}-frames.md"
    lines = [f"# Evidence Frames: {video.stem}", "", f"- Video: `{rel(video, repo)}`", f"- Frame plan: `{rel(plan_path, repo)}`", "", "## Frames", ""]
    for row in rows:
        lines.extend([f"### {format_stamp(row['timestamp'])}", "", f"![frame]({Path(row['path']).as_posix()})", "", f"- Reason: {row['reason']}", ""])
    md_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    print(json.dumps({"frames_dir": rel(frames_dir, repo), "frames_md": rel(md_path, repo), "frames": rows}, indent=2, ensure_ascii=False))
    return 0


def retention_candidates(repo: Path, video_name: str) -> dict[str, list[Path]]:
    input_dir, output_dir, processed_dir = ensure_dirs(repo)
    stem = Path(video_name).stem
    processed_video_dir = processed_dir / stem

    source_videos: list[Path] = []
    for ext in VIDEO_EXTS:
        source_videos.extend([input_dir / f"{stem}{ext}", processed_video_dir / f"{stem}{ext}"])

    audio_files: list[Path] = []
    for ext in AUDIO_EXTS:
        audio_files.extend([input_dir / f"{stem}{ext}", processed_video_dir / f"{stem}{ext}"])

    transcript_files: list[Path] = []
    for suffix in TRANSCRIPT_SUFFIXES:
        transcript_files.extend([input_dir / f"{stem}{suffix}", processed_video_dir / f"{stem}{suffix}"])

    frame_artifacts = [
        output_dir / f"{stem}-frame-plan.json",
        output_dir / f"{stem}-frames.md",
        output_dir / f"{stem}-frames",
    ]

    return {
        "source_videos": dedupe_paths([path for path in source_videos if path.exists()]),
        "audio": dedupe_paths([path for path in audio_files if path.exists()]),
        "transcripts": dedupe_paths([path for path in transcript_files if path.exists()]),
        "frame_artifacts": dedupe_paths([path for path in frame_artifacts if path.exists()]),
    }


def cleanup_retention(repo: Path, video_name: str, policy: str, confirm: bool) -> int:
    if policy not in RETENTION_POLICIES:
        print(f"Unknown retention policy: {policy}", file=sys.stderr)
        return 2
    candidates = retention_candidates(repo, video_name)
    delete_categories = {
        "final-only": ["source_videos", "audio", "transcripts", "frame_artifacts"],
        "transcripts": ["source_videos", "audio", "frame_artifacts"],
        "transcripts-audio": ["source_videos", "frame_artifacts"],
        "keep-all": [],
    }[policy]
    delete_paths = dedupe_paths([path for category in delete_categories for path in candidates[category]])
    keep_categories = [category for category in candidates if category not in delete_categories]
    keep_paths = dedupe_paths([path for category in keep_categories for path in candidates[category]])

    if not confirm or not delete_paths:
        print(
            json.dumps(
                {
                    "policy": policy,
                    "description": RETENTION_POLICIES[policy],
                    "requires_confirm_to_delete": bool(delete_paths),
                    "would_delete": [rel(path, repo) for path in delete_paths],
                    "would_keep_processing_files": [rel(path, repo) for path in keep_paths],
                    "final_artifacts_policy": "Requirements, tasks/cards, QA, validation notes, Jira drafts, and upload reports are kept.",
                },
                indent=2,
                ensure_ascii=False,
            )
        )
        return 0

    deleted: list[str] = []
    errors: list[dict[str, str]] = []
    for path in delete_paths:
        try:
            if path.is_dir():
                shutil.rmtree(path)
            else:
                path.unlink()
            deleted.append(rel(path, repo) or str(path))
        except OSError as exc:
            errors.append({"path": rel(path, repo) or str(path), "error": str(exc)})

    print(
        json.dumps(
            {
                "policy": policy,
                "description": RETENTION_POLICIES[policy],
                "deleted": deleted,
                "kept_processing_files": [rel(path, repo) for path in keep_paths if path.exists()],
                "final_artifacts_policy": "Requirements, tasks/cards, QA, validation notes, Jira drafts, and upload reports are kept.",
                "errors": errors,
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 1 if errors else 0


def archive(repo: Path, video_name: str) -> int:
    input_dir, _, processed_dir = ensure_dirs(repo)
    video = resolve_video(repo, video_name)
    if not video.exists():
        print(f"Video not found: {video}", file=sys.stderr)
        return 3
    transcript = find_transcript(video)
    audio = video.with_name(video.stem + ".wav")
    archive_dir = processed_dir / video.stem
    archive_dir.mkdir(parents=True, exist_ok=True)
    moved = []
    for candidate in (video, transcript, audio):
        if candidate and candidate.exists():
            target = archive_dir / candidate.name
            if target.exists():
                target = archive_dir / f"{candidate.stem}-archived{candidate.suffix}"
            shutil.move(str(candidate), str(target))
            moved.append(rel(target, repo))
    print(json.dumps({"archive_dir": rel(archive_dir, repo), "moved": moved}, indent=2))
    return 0


def cmd_init(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    input_dir, output_dir, processed_dir = ensure_dirs(repo)
    print(json.dumps({"input": rel(input_dir, repo), "output": rel(output_dir, repo), "processed": rel(processed_dir, repo)}, indent=2))
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    input_dir, output_dir, processed_dir = ensure_dirs(repo)
    openai_key, key_source = read_openai_key(repo)
    prefs_path = preferences_path(repo)
    payload = {
        "input_dir": rel(input_dir, repo),
        "output_dir": rel(output_dir, repo),
        "processed_dir": rel(processed_dir, repo),
        "preferences_file": rel(prefs_path, repo),
        "preferences_exists": prefs_path.exists(),
        "ffmpeg": tool_available("ffmpeg"),
        "ffprobe": tool_available("ffprobe"),
        "local_whisper": tool_available("whisper"),
        "local_whisper_command_template": bool(os.environ.get("VIDEO_TO_TASKS_WHISPER_COMMAND_TEMPLATE")),
        "env_file": rel(repo / ".env", repo) if (repo / ".env").exists() else None,
        "env_example": rel(repo / ".env.example", repo) if (repo / ".env.example").exists() else None,
        "openai_key_present": bool(openai_key),
        "openai_key_source": key_source,
        "videos": [item.to_dict(repo) for item in list_videos(repo)],
    }
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0


def cmd_import(args: argparse.Namespace) -> int:
    return import_recording(Path(args.repo).resolve(), args.source)


def cmd_setup_env(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    env_path = setup_env(repo)
    _, source = read_openai_key(repo)
    print(
        json.dumps(
            {
                "env_file": rel(env_path, repo),
                "openai_key_present": source is not None,
                "message": "Add OPENAI_API_KEY to this file before using OpenAI transcription. Do not paste the key into chat.",
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 0


def cmd_prepare(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    videos = list_videos(repo)
    if not videos:
        print("No videos found. Put recordings in docs/video-to-tasks/input/.", file=sys.stderr)
        return 3
    results = []
    for item in videos:
        extracted = extract_audio(item)
        results.append({**item.to_dict(repo), "audio_extracted_now": extracted})
    print(json.dumps({"prepared": results}, indent=2, ensure_ascii=False))
    return 0


def cmd_transcribe_openai(args: argparse.Namespace) -> int:
    if not args.confirm_openai:
        print("OpenAI transcription requires explicit user approval. Re-run with --confirm-openai only after approval.", file=sys.stderr)
        return 5
    return transcribe_openai(Path(args.repo).resolve(), args.video, args.model, args.force)


def cmd_transcribe_local(args: argparse.Namespace) -> int:
    return transcribe_local(
        Path(args.repo).resolve(),
        args.video,
        args.provider,
        args.model,
        args.output_format,
        args.command_template,
        args.force,
    )


def cmd_frame_plan(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    video = resolve_video(repo, args.video)
    if not video.exists():
        print(f"Video not found: {video}", file=sys.stderr)
        return 3
    transcript = find_transcript(video)
    if not transcript:
        print("Transcript is required before frame planning.", file=sys.stderr)
        return 4
    plan_path = build_frame_plan(video, transcript, repo, args.max_moments)
    print(json.dumps({"frame_plan": rel(plan_path, repo)}, indent=2))
    return 0


def cmd_jira_drafts(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    try:
        preferences, _ = read_preferences(repo)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 3
    tasks_path = resolve_repo_path(repo, args.tasks)
    if tasks_path is None or not tasks_path.exists():
        print(f"Tasks file not found: {tasks_path}", file=sys.stderr)
        return 3
    requirements_path = resolve_repo_path(repo, args.requirements)
    if args.requirements and (requirements_path is None or not requirements_path.exists()):
        print(f"Requirements file not found: {requirements_path}", file=sys.stderr)
        return 3
    frames_path = resolve_repo_path(repo, args.frames)
    if args.frames and (frames_path is None or not frames_path.exists()):
        print(f"Frames file not found: {frames_path}", file=sys.stderr)
        return 3
    frame_images_dir = resolve_repo_path(repo, args.frame_images_dir)
    if args.frame_images_dir and (frame_images_dir is None or not frame_images_dir.exists() or not frame_images_dir.is_dir()):
        print(f"Frame images directory not found: {frame_images_dir}", file=sys.stderr)
        return 3
    video_path = resolve_video(repo, args.video) if args.video else None
    if args.video and video_path and not video_path.exists():
        print(f"Video file not found: {video_path}", file=sys.stderr)
        return 3
    jira_preferences = preferences.get("jira", {})
    artifact_preferences = preferences.get("artifacts", {})
    project = args.project or jira_preferences.get("project")
    board = args.board or jira_preferences.get("board")
    output_language = args.output_language or artifact_preferences.get("output_language")
    send_to_backlog = args.send_to_backlog or jira_preferences.get("send_to_backlog") is True
    attach_frame_images = args.attach_frame_images or jira_preferences.get("attach_frame_images") is True
    try:
        json_path, md_path, count = write_jira_drafts(
            repo=repo,
            tasks_path=tasks_path,
            requirements_path=requirements_path,
            frames_path=frames_path,
            video_path=video_path,
            project=project,
            board=board,
            issue_type=args.issue_type,
            labels=args.label or [],
            send_to_backlog=send_to_backlog,
            output_language=output_language,
            attach_frame_images=attach_frame_images,
            frame_images_dir=frame_images_dir,
            output_stem=args.output_stem,
        )
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 4
    print(
        json.dumps(
            {
                "jira_issue_drafts_json": rel(json_path, repo),
                "jira_issue_drafts_md": rel(md_path, repo),
                "issue_count": count,
                "approval_required": True,
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 0


def cmd_task_frame_docs(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    tasks_path = resolve_repo_path(repo, args.tasks)
    frames_path = resolve_repo_path(repo, args.frames)
    if tasks_path is None or frames_path is None:
        print("--tasks and --frames are required.", file=sys.stderr)
        return 2
    return apply_task_frame_docs(repo, tasks_path, frames_path, args.confirm)


def cmd_cleanup(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    policy = args.policy
    if not policy:
        try:
            preferences, _ = read_preferences(repo)
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 3
        policy = preferences.get("cleanup", {}).get("policy")
    if not policy:
        print("--policy is required unless cleanup.policy is set in preferences.", file=sys.stderr)
        return 2
    return cleanup_retention(repo, args.video, policy, args.confirm)


def cmd_preferences(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    if args.action == "init":
        path = preferences_path(repo)
        if path.exists() and not args.force:
            print(f"Preferences already exist: {rel(path, repo)}. Use --force to rewrite defaults.", file=sys.stderr)
            return 4
        written = write_preferences(repo, json.loads(json.dumps(DEFAULT_PREFERENCES)))
        print(json.dumps({"preferences_file": rel(written, repo), "created": True}, indent=2))
        return 0

    try:
        preferences, exists = read_preferences(repo)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 3

    if args.action == "show":
        print(
            json.dumps(
                {
                    "preferences_file": rel(preferences_path(repo), repo),
                    "exists": exists,
                    "preferences": preferences,
                    "allowed_keys": PREFERENCE_KEYS,
                    "secret_policy": "Do not store API keys, OAuth tokens, passwords, cookies, or MCP auth data here.",
                },
                indent=2,
                ensure_ascii=False,
            )
        )
        return 0

    if args.action == "set":
        if args.key not in PREFERENCE_KEYS:
            print(f"Unknown preference key: {args.key}", file=sys.stderr)
            return 2
        if args.value is None:
            print("--value is required for preferences set.", file=sys.stderr)
            return 2
        try:
            value = parse_preference_value(args.key, args.value)
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 2
        set_nested_value(preferences, args.key, value)
        written = write_preferences(repo, preferences)
        print(
            json.dumps(
                {
                    "preferences_file": rel(written, repo),
                    "updated": {args.key: value},
                    "secret_policy": "Do not store API keys, OAuth tokens, passwords, cookies, or MCP auth data here.",
                },
                indent=2,
                ensure_ascii=False,
            )
        )
        return 0

    print(f"Unknown preferences action: {args.action}", file=sys.stderr)
    return 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Convert recorded walkthroughs into task-ready evidence.")
    parser.add_argument("--repo", default=".", help="Repository root (default: current directory)")
    sub = parser.add_subparsers(dest="command", required=True)

    init_p = sub.add_parser("init", help="Create local workflow folders")
    init_p.set_defaults(func=cmd_init)

    check_p = sub.add_parser("check", help="Report workflow state")
    check_p.set_defaults(func=cmd_check)

    import_p = sub.add_parser("import", help="Copy an accessible recording or recording folder into workflow input")
    import_p.add_argument("--source", required=True, help="Local video file or directory containing recordings")
    import_p.set_defaults(func=cmd_import)

    setup_env_p = sub.add_parser("setup-env", help="Create local .env from .env.example when missing")
    setup_env_p.set_defaults(func=cmd_setup_env)

    preferences_p = sub.add_parser("preferences", help="Show or update local non-secret workflow preferences")
    preferences_p.add_argument("action", choices=["show", "init", "set"])
    preferences_p.add_argument("--key", choices=sorted(PREFERENCE_KEYS), help="Preference key for the set action")
    preferences_p.add_argument("--value", help="Preference value for the set action; use null to clear")
    preferences_p.add_argument("--force", action="store_true", help="Allow init to rewrite the local preferences file")
    preferences_p.set_defaults(func=cmd_preferences)

    prepare_p = sub.add_parser("prepare", help="Extract local audio for videos")
    prepare_p.set_defaults(func=cmd_prepare)

    transcribe_p = sub.add_parser("transcribe-openai", help="Create transcript with OpenAI after explicit approval")
    transcribe_p.add_argument("--video", required=True)
    transcribe_p.add_argument("--model", default="whisper-1")
    transcribe_p.add_argument("--confirm-openai", action="store_true")
    transcribe_p.add_argument("--force", action="store_true")
    transcribe_p.set_defaults(func=cmd_transcribe_openai)

    local_transcribe_p = sub.add_parser("transcribe-local", help="Create transcript with a locally configured transcription provider")
    local_transcribe_p.add_argument("--video", required=True)
    local_transcribe_p.add_argument("--provider", default="whisper", choices=["whisper"])
    local_transcribe_p.add_argument("--model", default="base")
    local_transcribe_p.add_argument("--output-format", default="vtt", choices=["vtt", "srt", "txt"])
    local_transcribe_p.add_argument("--command-template")
    local_transcribe_p.add_argument("--force", action="store_true")
    local_transcribe_p.set_defaults(func=cmd_transcribe_local)

    plan_p = sub.add_parser("frame-plan", help="Create timestamp plan from transcript intent")
    plan_p.add_argument("--video", required=True)
    plan_p.add_argument("--max-moments", type=int, default=12)
    plan_p.set_defaults(func=cmd_frame_plan)

    frames_p = sub.add_parser("extract-frames", help="Extract frames around frame-plan moments")
    frames_p.add_argument("--video", required=True)
    frames_p.add_argument("--before", type=float, default=1.0)
    frames_p.add_argument("--after", type=float, default=1.0)
    frames_p.add_argument("--resolution", type=int, default=1024)
    frames_p.set_defaults(func=lambda args: extract_frames(Path(args.repo).resolve(), args.video, args.before, args.after, args.resolution))

    jira_p = sub.add_parser("jira-drafts", help="Create Jira issue drafts from generated Markdown task checkboxes")
    jira_p.add_argument("--tasks", required=True, help="Path to generated tasks Markdown file")
    jira_p.add_argument("--requirements", help="Optional requirements summary path to link as evidence")
    jira_p.add_argument("--frames", help="Optional evidence frames Markdown path to link as evidence")
    jira_p.add_argument("--video", help="Optional source video path or name to link as evidence")
    jira_p.add_argument("--project", help="Jira project key or name for draft metadata")
    jira_p.add_argument("--board", help="Jira board name or id for draft metadata")
    jira_p.add_argument("--issue-type", default="Task", help="Jira issue type label for draft metadata")
    jira_p.add_argument("--label", action="append", help="Label to include on every draft issue; repeatable")
    jira_p.add_argument("--send-to-backlog", action="store_true", help="Mark drafts for backlog upload after approval")
    jira_p.add_argument("--output-language", help="Language requested for Jira draft/card output")
    jira_p.add_argument("--attach-frame-images", action="store_true", help="Mark drafts so approved Jira upload should attach extracted frame images")
    jira_p.add_argument("--frame-images-dir", help="Optional extracted frame image directory; defaults to <video-stem>-frames when available")
    jira_p.add_argument("--output-stem", help="Output filename stem; defaults to the tasks filename stem")
    jira_p.set_defaults(func=cmd_jira_drafts)

    task_frame_p = sub.add_parser("task-frame-docs", help="Preview or add extracted frame documentation to a tasks Markdown file")
    task_frame_p.add_argument("--tasks", required=True, help="Path to generated tasks Markdown file")
    task_frame_p.add_argument("--frames", required=True, help="Path to generated frames Markdown file")
    task_frame_p.add_argument("--confirm", action="store_true", help="Actually update the tasks file; omit to preview only")
    task_frame_p.set_defaults(func=cmd_task_frame_docs)

    cleanup_p = sub.add_parser("cleanup", help="Preview or apply post-processing retention cleanup")
    cleanup_p.add_argument("--video", required=True, help="Video filename or stem to clean up")
    cleanup_p.add_argument("--policy", choices=sorted(RETENTION_POLICIES), help="Retention policy to apply; defaults to cleanup.policy preference when set")
    cleanup_p.add_argument("--confirm", action="store_true", help="Actually delete files; omit to preview only")
    cleanup_p.set_defaults(func=cmd_cleanup)

    archive_p = sub.add_parser("archive", help="Move source media/transcript into processed")
    archive_p.add_argument("--video", required=True)
    archive_p.set_defaults(func=lambda args: archive(Path(args.repo).resolve(), args.video))
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())

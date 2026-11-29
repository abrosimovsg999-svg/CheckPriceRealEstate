"""Intake: turn whatever a broker sent (PDF, photo, Word, archive...) into files Claude can read.

Runtime is the standard library only. External converters (libreoffice, ImageMagick, heif-convert,
7z/unrar/bsdtar, sips) are optional helpers found with `shutil.which`; without them the file is
skipped with a Russian reason, never a crash.

The input is untrusted (archives from strangers' forwards): member paths are never used on disk
(everything gets a generated name inside the job directory), symlinks/devices are skipped, and
member count, per-file and total size are limited both from headers and while streaming.
Everything unpacked or converted lives in a per-job directory under `inbox/` (`job_dir`) which is
removed in a `finally`: it holds personal data.
"""
from __future__ import annotations

import html.parser
import logging
import os
import re
import shutil
import signal
import stat
import subprocess
import tarfile
import tempfile
import xml.etree.ElementTree as ET
import zipfile
import zlib
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Optional

from . import config

log = logging.getLogger(__name__)

# --- limits (module level so tests can lower them)
# Defaults scale with the Bot API mode (config.load_limits); env: INTAKE_MAX_MEMBERS / _FILE_MB / _TOTAL_MB.
MAX_MEMBERS = config.INTAKE_MAX_MEMBERS       # extracted (non-video) files inside archives, nested included
MAX_FILE_BYTES = config.INTAKE_MAX_FILE_MB << 20     # one file
MAX_TOTAL_BYTES = config.INTAKE_MAX_TOTAL_MB << 20   # everything actually unpacked
MAX_RATIO = 250                       # declared / compressed size of one big member above which it is a bomb
RATIO_MIN_BYTES = 20 << 20            # ... applied only to members at least this large
DISK_FACTOR = 2                       # free space needed = this x bytes about to be written
BIG_PDF_BYTES = 30 << 20              # larger / more pages than this: shrink to the first pages
BIG_PDF_PAGES = 100
BIG_IMAGE_BYTES = 5 << 20
FIRST_PAGES = 5
MAX_LLM_FILES = 12                    # candidates handed to one `claude -p`
MAX_DEPTH = 1                         # an archive inside an archive is opened, one more level is not
TIFF_PAGES = 5
HUGE_SIDE_PX = 6000                   # larger images are downscaled (if a converter exists)
RESIZE_TO_PX = 3000
MAX_TEXT_CHARS = 300_000
CONVERT_TIMEOUT_S = 60
OFFICE_TIMEOUT_S = 90
ARCHIVE_TIMEOUT_S = 120

MSG_PASSWORD = "Архив с паролем — пришлите без пароля или сам документ."
MSG_BAD_ARCHIVE = "Не удалось открыть архив — пришлите ZIP ещё раз или сам документ."
MSG_NO_TOOL = "Архивы RAR/7z на сервере пока не открываются — пришлите ZIP или сам документ (PDF)."
MSG_OTHER_TYPE = "этот тип файла пока не учитывается"
MSG_VIDEO = "видео и аудио пока не учитываются"
MSG_VIDEO_SKIPPED = "видео и аудио не распаковывались"
MSG_NO_DISK = "На сервере не хватает места для распаковки архива — пришлите только Title Deed или Oqood."
MSG_BOMB = "Архив отклонён: слишком большая степень сжатия. Пришлите сам документ."


class IntakeError(Exception):
    """Hard refusal; the message is Russian and safe to show to the broker."""


@dataclass
class Skipped:
    name: str
    reason: str


@dataclass
class Candidate:
    path: Path            # file inside the job dir, safe generated name
    name: str             # sanitised display name (never used as a path)
    kind: str             # "pdf" | "image" | "text"
    origin: str = ""      # sanitised original path (folders included), for ranking only
    score: int = 0


@dataclass
class IntakeResult:
    candidates: list[Candidate] = field(default_factory=list)   # best first
    skipped: list[Skipped] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    from_archive: bool = False


# ---------------------------------------------------------------- small helpers

_CTRL = re.compile(r"[\x00-\x1f\x7f‎‏‪-‮⁦-⁩]")


def safe_name(name: str, limit: int = 60) -> str:
    """Display name: last path component, no control / bidi characters, bounded."""
    base = re.split(r"[\\/]", name or "")[-1]
    base = " ".join(_CTRL.sub(" ", base).split())
    if len(base) > limit:
        stem, ext = os.path.splitext(base)
        base = stem[: max(1, limit - len(ext))] + ext[:10]
    return base or "файл"


def _safe_origin(name: str) -> str:
    return " ".join(_CTRL.sub(" ", name or "").replace("\\", "/").split())[:300]


def _slug(name: str) -> str:
    stem = os.path.splitext(safe_name(name))[0]
    return re.sub(r"[^A-Za-z0-9_-]+", "_", stem).strip("_")[:32] or "file"


KNOWN_DOC_EXT = {"pdf", "jpg", "jpeg", "png", "webp", "gif", "heic", "heif", "tif", "tiff", "bmp", "avif", "doc",
                 "docx", "rtf", "odt", "xls", "xlsx", "ods", "ppt", "pptx", "odp", "txt", "md", "html", "htm",
                 "zip", "tar", "gz", "tgz", "rar", "7z"}
UNKNOWN_EXT_MAX = 25 << 20


def prefilter(name: str, size: int) -> Optional[str]:
    """Reason NOT to unpack an archive member (decided from the member list, before any byte is written)."""
    ext = os.path.splitext(name)[1].lower().lstrip(".")
    if ext in VIDEO_EXT:
        return MSG_VIDEO_SKIPPED
    if ext not in KNOWN_DOC_EXT and size > UNKNOWN_EXT_MAX:
        return "большой файл неизвестного типа не распаковывался"
    return None


def _is_junk(name: str) -> bool:
    parts = [p for p in re.split(r"[\\/]", name) if p]
    if not parts:
        return True
    if "__MACOSX" in parts:
        return True
    if any(p.startswith(".") and p not in (".", "..") for p in parts):   # dotfiles, .DS_Store, ._ forks
        return True
    return parts[-1].lower() in ("thumbs.db", "desktop.ini")


def _which(*names: str) -> Optional[str]:
    for n in names:
        p = shutil.which(n)
        if p:
            return p
    return None


def _run(cmd: list, timeout: int, env: Optional[dict] = None, cwd: Optional[str] = None) -> tuple[int, str]:
    """Run a helper without a shell, in its own process group; kill the group on timeout.
    Returns (returncode, combined output); returncode -9 means timeout."""
    try:
        p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             env=env, cwd=cwd, start_new_session=True)
    except OSError as e:
        return 127, str(e)
    try:
        out, _ = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except OSError:
            p.kill()
        p.communicate()
        return -9, "timeout"
    return p.returncode, (out or b"").decode("utf-8", "replace")[-2000:]


def _fsize_limited(cmd: list) -> list:
    """Cap the size of any single file a helper may write (disk-bomb guard), where `prlimit` exists."""
    pl = shutil.which("prlimit")
    return [pl, f"--fsize={MAX_FILE_BYTES + (1 << 20)}", "--", *cmd] if pl else cmd


# ---------------------------------------------------------------- type detection

IMAGE_KINDS = {"jpg", "png", "webp", "gif"}
DIRECT_KINDS = {"pdf"} | IMAGE_KINDS
ARCHIVE_KINDS = {"zip", "tar", "rar", "7z"}
OFFICE_KINDS = {"doc", "rtf", "odt", "xlsx", "xls", "pptx", "ppt", "ods", "odp"}
CONVERT_IMAGE_KINDS = {"heic", "tiff", "bmp", "avif"}
VIDEO_EXT = {"mp4", "mov", "avi", "mkv", "webm", "m4v", "3gp", "wmv", "flv", "mp3", "wav", "m4a", "aac",
             "ogg", "opus", "flac", "amr"}
_HEIC_BRANDS = {b"heic", b"heix", b"hevc", b"hevx", b"heim", b"heis", b"mif1", b"msf1"}
_EXT_FALLBACK = {
    "pdf": "pdf", "jpg": "jpg", "jpeg": "jpg", "png": "png", "webp": "webp", "gif": "gif",
    "doc": "doc", "rtf": "rtf", "odt": "odt", "xls": "xls", "ppt": "ppt", "ods": "ods", "odp": "odp",
    "xlsx": "xlsx", "pptx": "pptx", "docx": "docx", "txt": "text", "md": "text", "markdown": "text",
    "html": "html", "htm": "html", "heic": "heic", "heif": "heic", "tif": "tiff", "tiff": "tiff", "bmp": "bmp",
    "avif": "avif",
}


def _zip_flavour(path: Path) -> str:
    try:
        with zipfile.ZipFile(path) as zf:
            names = set(zf.namelist())
            if "[Content_Types].xml" in names:
                if any(n.startswith("word/") for n in names):
                    return "docx"
                if any(n.startswith("xl/") for n in names):
                    return "xlsx"
                if any(n.startswith("ppt/") for n in names):
                    return "pptx"
            if "mimetype" in names:
                mt = zf.read("mimetype")[:100].lower()
                for key, kind in ((b"opendocument.text", "odt"), (b"opendocument.spreadsheet", "ods"),
                                  (b"opendocument.presentation", "odp")):
                    if key in mt:
                        return kind
    except (zipfile.BadZipFile, OSError, RuntimeError, NotImplementedError, EOFError, zlib.error):
        pass
    return "zip"


def detect(path: Path, name: str = "") -> str:
    """File type by magic bytes first, extension only as a hint/fallback."""
    ext = os.path.splitext(name or path.name)[1].lower().lstrip(".")
    try:
        with open(path, "rb") as fh:
            head = fh.read(4096)
    except OSError:
        return "unknown"
    if b"%PDF-" in head[:1024]:
        return "pdf"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if head.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "webp"
    if head[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if head[:4] in (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08"):
        return _zip_flavour(path)
    if head.startswith(b"Rar!\x1a\x07"):
        return "rar"
    if head.startswith(b"7z\xbc\xaf\x27\x1c"):
        return "7z"
    if head[:2] == b"\x1f\x8b" or head[:3] == b"BZh" or head[:6] == b"\xfd7zXZ\x00" or head[257:262] == b"ustar":
        return "tar"
    if head[:4] == b"\xd0\xcf\x11\xe0":
        return ext if ext in ("doc", "xls", "ppt") else "doc"
    if head.lstrip()[:5] == b"{\\rtf":
        return "rtf"
    if head[4:8] == b"ftyp":
        brand = head[8:12]
        if brand in _HEIC_BRANDS:
            return "heic"
        if brand in (b"avif", b"avis"):
            return "avif"
        return "video"
    if head[:4] in (b"II*\x00", b"MM\x00*", b"II+\x00", b"MM\x00+"):
        return "tiff"
    if head[:2] == b"BM" and len(head) >= 18 and int.from_bytes(head[14:18], "little") in (12, 40, 52, 56, 64, 108, 124):
        return "bmp"
    if (head[:4] in (b"\x1aE\xdf\xa3", b"OggS", b"fLaC", b"FLV\x01") or head[:3] == b"ID3"
            or (head[:4] == b"RIFF" and head[8:12] in (b"AVI ", b"WAVE"))):
        return "video"
    if ext in VIDEO_EXT:
        return "video"
    low = head[:600].lower()
    if ext in ("html", "htm") or b"<!doctype html" in low or b"<html" in low:
        return "html"
    return _EXT_FALLBACK.get(ext, "unknown")


# ---------------------------------------------------------------- ranking

_STRONG = ("title deed", "title_deed", "title-deed", "titledeed", "oqood", "oqod", "uqood", "ownership",
           "ملكية", "عقود", "عقد")
_MEDIUM = ("deed", "certificate", "شهادة")
_TD_TOKEN = re.compile(r"(?<![a-z0-9])td(?![a-z0-9])")
_PHOTO = re.compile(r"(?:^|/)(?:img|dsc|dscn|dscf|pxl|mvimg|image|photo|pic|screenshot|whatsapp)[ _\-.0-9]|whatsapp",
                    re.I)
_NOT_DOC = ("floor plan", "floorplan", "layout", "brochure", "render", "photo", "plan")
_ID_DOC = re.compile(r"passport|emirates[ _\-]?id|(?<![a-z0-9])eid(?![a-z0-9])|visa|паспорт|جواز|هوية", re.I)


def score_name(origin: str, kind: str) -> int:
    s = origin.lower()
    sc = 0
    if any(k in s for k in _STRONG):
        sc += 100
    elif any(k in s for k in _MEDIUM) or _TD_TOKEN.search(s):
        sc += 60
    if _PHOTO.search(s):
        sc -= 50
    if any(k in s for k in _NOT_DOC):
        sc -= 20
    if re.search(r"(?<![a-z0-9])spa(?![a-z0-9])", s):
        sc -= 5
    sc += {"pdf": 20, "text": 8, "image": 5}.get(kind, 0)
    return sc


def rank(cands: list[Candidate]) -> list[Candidate]:
    for c in cands:
        c.score = score_name(c.origin or c.name, c.kind)
    return sorted(cands, key=lambda c: -c.score)       # stable: arrival order breaks ties


def guess_kind_by_name(origin: str) -> str:
    """floor_plan | spa | photo | other, from the file name only (for files not shown to the LLM)."""
    s = origin.lower()
    if any(k in s for k in ("floor plan", "floorplan", "layout", "plan")):
        return "floor_plan"
    if re.search(r"(?<![a-z0-9])spa(?![a-z0-9])", s) or "sale and purchase" in s:
        return "spa"
    if _PHOTO.search(s) or re.search(r"\.(jpe?g|png|webp|gif)$", s):
        return "photo"
    return "other"


# ---------------------------------------------------------------- job directory

@contextmanager
def job_dir(inbox):
    """Per-job directory under `inbox/`. Always removed, success or failure."""
    inbox = Path(inbox)
    inbox.mkdir(parents=True, exist_ok=True)
    d = Path(tempfile.mkdtemp(prefix="job_", dir=str(inbox))).resolve()
    try:
        os.chmod(d, 0o700)
    except OSError:
        pass
    try:
        yield d
    finally:
        shutil.rmtree(d, ignore_errors=True)


# ---------------------------------------------------------------- the worker

class _Budget:
    def __init__(self) -> None:
        self.members = 0
        self.total = 0

    def member(self) -> None:
        self.members += 1
        if self.members > MAX_MEMBERS:
            raise IntakeError(f"В архиве слишком много файлов (больше {MAX_MEMBERS}) — "
                              "пришлите только Title Deed или Oqood.")

    def add(self, n: int) -> None:
        self.total += n
        if self.total > MAX_TOTAL_BYTES:
            raise IntakeError(f"Архив слишком большой после распаковки (больше {MAX_TOTAL_BYTES >> 20} МБ) — "
                              "пришлите только Title Deed или Oqood.")


def check_disk(path: Path, needed: int) -> None:
    """Refuse when less than DISK_FACTOR x `needed` bytes are free where we are about to write."""
    try:
        free = shutil.disk_usage(path).free
    except OSError:
        return
    if free < DISK_FACTOR * needed:
        raise IntakeError(MSG_NO_DISK)


class _Intake:
    def __init__(self, workdir: Path) -> None:
        self.workdir = Path(workdir)
        self.res = IntakeResult()
        self.budget = _Budget()
        self.n = 0

    # -- naming / copying
    def _new_path(self, label: str, ext: str) -> Path:
        self.n += 1
        return self.workdir / f"{self.n:03d}_{_slug(label)}{ext}"

    def _copy_limited(self, src, dest: Path) -> int:
        """Stream `src` into `dest`, enforcing per-file and total caps while reading."""
        size = 0
        try:
            with open(dest, "wb") as out:
                while True:
                    chunk = src.read(1 << 16)
                    if not chunk:
                        break
                    size += len(chunk)
                    self.budget.add(len(chunk))
                    if size > MAX_FILE_BYTES:
                        raise IntakeError("Файл в архиве оказался больше, чем заявлено в заголовке — "
                                          "архив отклонён. Пришлите сам документ.")
                    out.write(chunk)
        except BaseException:
            dest.unlink(missing_ok=True)
            raise
        return size

    def skip(self, name: str, reason: str) -> None:
        self.res.skipped.append(Skipped(safe_name(name), reason))

    # -- entry
    def add_file(self, path: Path, display: str, origin: str, depth: int = 0) -> None:
        """Classify one file that already sits inside the job dir (or is the original upload)."""
        try:
            size = path.stat().st_size
        except OSError:
            return self.skip(display, "файл не читается")
        if size == 0:
            return self.skip(display, "пустой файл")
        if _ID_DOC.search(origin or display):
            return self.skip(display, "похоже на удостоверение личности — не читается")
        kind = detect(path, display)
        if size > MAX_FILE_BYTES and kind not in ARCHIVE_KINDS:      # an archive is bounded by what we unpack
            return self.skip(display, f"файл больше {MAX_FILE_BYTES >> 20} МБ")
        if kind in ARCHIVE_KINDS:
            if depth > MAX_DEPTH:
                return self.skip(display, "архив внутри архива глубже одного уровня не открывается")
            self.res.from_archive = True
            return self._open_archive(path, kind, display, depth)
        handler = {
            "pdf": self._keep, "png": self._keep, "jpg": self._keep, "webp": self._keep, "gif": self._keep,
            "docx": self._docx, "text": self._text, "html": self._html,
        }.get(kind)
        if handler is not None:
            return handler(path, display, origin, kind)
        if kind in OFFICE_KINDS:
            return self._office(path, display, origin, kind)
        if kind in CONVERT_IMAGE_KINDS:
            return self._convert_image(path, display, origin, kind)
        if kind == "video":
            return self.skip(display, MSG_VIDEO)
        self.skip(display, MSG_OTHER_TYPE)

    def _add_candidate(self, path: Path, display: str, origin: str, kind: str) -> None:
        self.res.candidates.append(Candidate(path, safe_name(display), kind, _safe_origin(origin or display)))

    # -- direct files
    def _keep(self, path: Path, display: str, origin: str, kind: str) -> None:
        ext = {"pdf": ".pdf", "png": ".png", "jpg": ".jpg", "webp": ".webp", "gif": ".gif"}[kind]
        dest = self._new_path(display, ext)
        if path.resolve() != dest.resolve():
            _move_or_copy(path, dest)
        if kind in IMAGE_KINDS:
            dest = self._maybe_downscale(dest, kind)
            if dest is None:
                return self.skip(display, f"изображение больше {BIG_IMAGE_BYTES >> 20} МБ, уменьшить его на сервере "
                                          "нечем — пришлите фото поменьше или PDF")
        else:
            pieces = self._maybe_shrink_pdf(dest, display)
            if pieces is None:
                return
            for i, (pth, k) in enumerate(pieces):
                self._add_candidate(pth, display if len(pieces) == 1 else f"{display} (стр. {i + 1})", origin, k)
            return
        self._add_candidate(dest, display, origin, "image")

    def _maybe_downscale(self, path: Path, kind: str) -> Optional[Path]:
        """Returns the (possibly shrunk) image, or None when it is too big and nothing can shrink it."""
        w, h = image_size(path, kind)
        big = max(w or 0, h or 0) > HUGE_SIDE_PX or path.stat().st_size > BIG_IMAGE_BYTES
        if not big:
            return path
        exe = _which("magick", "convert")
        if exe:
            out = path.with_name(path.stem + "_s.jpg")
            cmd = [exe, str(path) + "[0]", "-auto-orient", "-resize", f"{RESIZE_TO_PX}x{RESIZE_TO_PX}>",
                   "-quality", "88", str(out)]
            rc, _ = _run(cmd, CONVERT_TIMEOUT_S)
            if rc == 0 and out.exists() and out.stat().st_size > 0:
                path.unlink(missing_ok=True)
                self.res.notes.append("Очень большое изображение уменьшено перед чтением.")
                return out
            out.unlink(missing_ok=True)
        return None if path.stat().st_size > BIG_IMAGE_BYTES else path

    def _maybe_shrink_pdf(self, path: Path, display: str) -> Optional[list]:
        """[(path, kind)] to use for this PDF, or None (skipped with a reason). A huge PDF is cut to its
        first pages: the deed's data is there."""
        size = path.stat().st_size
        pages = pdf_page_count(path) if size <= BIG_PDF_BYTES * 4 else None
        if size <= BIG_PDF_BYTES and (pages is None or pages <= BIG_PDF_PAGES):
            return [(path, "pdf")]
        reason = (f"PDF слишком большой для чтения ({size >> 20} МБ" + (f", {pages} стр." if pages else "") +
                  ") — пришлите первые страницы с данными о юните или сжатый PDF")
        base = path.with_name(path.stem + "_p")
        pdftoppm, gs, qpdf = _which("pdftoppm"), _which("gs"), _which("qpdf")
        attempts = []
        if pdftoppm:
            attempts.append(([pdftoppm, "-r", "110", "-f", "1", "-l", str(FIRST_PAGES), "-jpeg", str(path), str(base)],
                             "*.jpg", "image"))
        if gs:
            attempts.append(([gs, "-q", "-dNOPAUSE", "-dBATCH", "-dSAFER", "-sDEVICE=jpeg", "-r110", "-dFirstPage=1",
                              f"-dLastPage={FIRST_PAGES}", f"-sOutputFile={base}-%d.jpg", str(path)], "*.jpg", "image"))
        if qpdf:
            attempts.append(([qpdf, str(path), "--pages", ".", f"1-{FIRST_PAGES}", "--", f"{base}.pdf"], "*.pdf", "pdf"))
        for cmd, pat, kind in attempts:
            rc, _ = _run(cmd, OFFICE_TIMEOUT_S)
            outs = sorted(path.parent.glob(base.name + pat))
            outs = [o for o in outs if o.stat().st_size > 0]
            if rc == 0 and outs and sum(o.stat().st_size for o in outs) <= BIG_PDF_BYTES:
                path.unlink(missing_ok=True)
                self.res.notes.append(f"Большой PDF: прочитаны только первые {min(FIRST_PAGES, pages or FIRST_PAGES)} страниц.")
                return [(o, kind) for o in outs]
            for o in outs:
                o.unlink(missing_ok=True)
        path.unlink(missing_ok=True)
        self.skip(display, reason)
        return None

    # -- text-like
    def _write_text(self, display: str, text: str) -> Path:
        dest = self._new_path(display, ".txt")
        dest.write_text(text[:MAX_TEXT_CHARS], encoding="utf-8")
        return dest

    def _text(self, path: Path, display: str, origin: str, kind: str) -> None:
        raw = path.read_bytes()
        if b"\x00" in raw[:4096]:
            return self.skip(display, MSG_OTHER_TYPE)
        text = raw.decode("utf-8", "replace")
        if not text.strip():
            return self.skip(display, "в файле нет текста")
        self._add_candidate(self._write_text(display, text), display, origin, "text")

    def _html(self, path: Path, display: str, origin: str, kind: str) -> None:
        text = html_to_text(path.read_bytes().decode("utf-8", "replace"))
        if not text.strip():
            return self.skip(display, "в файле нет текста")
        self._add_candidate(self._write_text(display, text), display, origin, "text")

    def _docx(self, path: Path, display: str, origin: str, kind: str) -> None:
        try:
            text, media = docx_extract(path, self)
        except (zipfile.BadZipFile, ET.ParseError, KeyError, OSError, ValueError, RuntimeError, zlib.error):
            return self.skip(display, "документ Word не открывается")
        if text.strip():
            self._add_candidate(self._write_text(display, text), display, origin, "text")
        for i, (mkind, data) in enumerate(media[:5], 1):          # a scanned deed pasted into Word
            dest = self._new_path(f"{display}_img{i}", f".{mkind}")
            dest.write_bytes(data)
            self._add_candidate(dest, f"{display} (рисунок {i})", origin, "image")
        if not text.strip() and not media:
            self.skip(display, "в документе нет текста")

    # -- converters
    def _office(self, path: Path, display: str, origin: str, kind: str) -> None:
        exe = _which("libreoffice", "soffice")
        if not exe:
            return self.skip(display, f"формат {kind.upper()} на сервере пока не открывается — "
                                      "пришлите PDF или DOCX")
        tmp = Path(tempfile.mkdtemp(prefix="lo_", dir=str(self.workdir)))
        try:
            src = tmp / f"in.{kind}"
            _move_or_copy(path, src, keep=True)
            out = tmp / "out"
            out.mkdir()
            prof = tmp / "profile"
            env = dict(os.environ, HOME=str(tmp))
            cmd = [exe, "--headless", "--norestore", "--nolockcheck", f"-env:UserInstallation={prof.as_uri()}",
                   "--convert-to", "pdf", "--outdir", str(out), str(src)]
            rc, _ = _run(cmd, OFFICE_TIMEOUT_S, env=env, cwd=str(tmp))
            pdf = out / "in.pdf"
            if rc != 0 or not pdf.exists() or pdf.stat().st_size == 0:
                return self.skip(display, "не удалось преобразовать в PDF — пришлите PDF")
            if pdf.stat().st_size > MAX_FILE_BYTES:
                return self.skip(display, f"после преобразования файл больше {MAX_FILE_BYTES >> 20} МБ")
            dest = self._new_path(display, ".pdf")
            shutil.move(str(pdf), dest)
            self._add_candidate(dest, display, origin, "pdf")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def _convert_image(self, path: Path, display: str, origin: str, kind: str) -> None:
        label = {"heic": "HEIC", "tiff": "TIFF", "bmp": "BMP", "avif": "AVIF"}[kind]
        reason = f"Формат {label} на сервере пока не открывается — пришлите JPG или PDF"
        tools = []
        if kind == "heic":
            tools.append(("heif", _which("heif-convert")))
        tools += [("magick", _which("magick")), ("convert", _which("convert")), ("sips", _which("sips"))]
        tools = [(n, p) for n, p in tools if p]
        if not tools:
            return self.skip(display, reason)
        pages = TIFF_PAGES if kind == "tiff" else 1
        typed = self._new_path(display, {"heic": ".heic", "tiff": ".tif", "bmp": ".bmp", "avif": ".avif"}[kind])
        shutil.move(str(path), typed)
        path = typed
        base = self.workdir / f"conv_{self.n + 1}"
        self.n += 1
        for name, exe in tools:
            for old in self.workdir.glob(base.name + "*"):
                old.unlink(missing_ok=True)
            if name == "heif":
                cmd = [exe, str(path), f"{base}.jpg"]
            elif name == "sips":
                cmd = [exe, "-s", "format", "jpeg", str(path), "--out", f"{base}.jpg"]
            else:
                cmd = [exe, f"{path}[0-{pages - 1}]", "-auto-orient", "-resize", f"{RESIZE_TO_PX}x{RESIZE_TO_PX}>",
                       "-quality", "88", f"{base}-%d.jpg"]
            rc, _ = _run(cmd, CONVERT_TIMEOUT_S)
            outs = sorted(self.workdir.glob(base.name + "*.jpg"))
            if rc != 0 and name in ("magick", "convert"):      # some builds reject a page range on 1-page files
                cmd = [exe, f"{path}[0]", "-auto-orient", "-resize", f"{RESIZE_TO_PX}x{RESIZE_TO_PX}>",
                       "-quality", "88", f"{base}-0.jpg"]
                rc, _ = _run(cmd, CONVERT_TIMEOUT_S)
                outs = sorted(self.workdir.glob(base.name + "*.jpg"))
            outs = [o for o in outs if o.stat().st_size > 0][:pages]
            if rc == 0 and outs:
                for i, o in enumerate(outs, 1):
                    dest = self._new_path(display, ".jpg")
                    shutil.move(str(o), dest)
                    self._add_candidate(dest, display if len(outs) == 1 else f"{display} (стр. {i})", origin, "image")
                for rest in self.workdir.glob(base.name + "*"):
                    rest.unlink(missing_ok=True)
                return
        for rest in self.workdir.glob(base.name + "*"):
            rest.unlink(missing_ok=True)
        self.skip(display, reason)

    # -- archives
    def _open_archive(self, path: Path, kind: str, display: str, depth: int) -> None:
        if kind == "zip":
            return self._zip(path, display, depth)
        if kind == "tar":
            return self._tar(path, display, depth)
        return self._external_archive(path, kind, display, depth)

    def _take(self, stream, member: str, depth: int) -> None:
        """One archive member -> job dir under a generated name -> classified."""
        raw = self._new_path(member, ".bin")
        self._copy_limited(stream, raw)
        try:
            self.add_file(raw, safe_name(member), member, depth + 1)
        finally:
            raw.unlink(missing_ok=True)

    def _zip(self, path: Path, display: str, depth: int) -> None:
        try:
            zf = zipfile.ZipFile(path)
        except (zipfile.BadZipFile, OSError, EOFError, zlib.error, NotImplementedError):
            raise IntakeError(MSG_BAD_ARCHIVE)
        with zf:
            infos = zf.infolist()
            if len(infos) > MAX_MEMBERS * 20:
                raise IntakeError(f"В архиве слишком много файлов (больше {MAX_MEMBERS}) — "
                                  "пришлите только Title Deed или Oqood.")
            real = []
            for zi in infos:
                if zi.is_dir() or _is_junk(zi.filename):
                    continue
                fmt = stat.S_IFMT(zi.external_attr >> 16)    # 0 when the writer set only permission bits
                if fmt and fmt != stat.S_IFREG:
                    self.skip(zi.filename, "ссылка или служебный файл")
                    continue
                real.append(zi)
            if any(zi.flag_bits & 0x1 for zi in real):
                raise IntakeError(MSG_PASSWORD)
            selected = []
            for zi in real:                                     # decide from the member list: nothing written yet
                why = prefilter(zi.filename, zi.file_size)
                if why:
                    self.skip(zi.filename, why)
                else:
                    selected.append(zi)
            for zi in selected:
                if zi.file_size >= RATIO_MIN_BYTES and (zi.compress_size <= 0 or zi.file_size / zi.compress_size > MAX_RATIO):
                    raise IntakeError(MSG_BOMB)
            need = sum(zi.file_size for zi in selected if zi.file_size <= MAX_FILE_BYTES)
            if need > MAX_TOTAL_BYTES - self.budget.total:
                raise IntakeError(f"Архив слишком большой после распаковки (больше {MAX_TOTAL_BYTES >> 20} МБ) — "
                                  "пришлите только Title Deed или Oqood.")
            if len(selected) + self.budget.members > MAX_MEMBERS:
                raise IntakeError(f"В архиве слишком много файлов (больше {MAX_MEMBERS}) — "
                                  "пришлите только Title Deed или Oqood.")
            check_disk(self.workdir, need)
            for zi in selected:
                self.budget.member()
                if zi.file_size > MAX_FILE_BYTES:
                    self.skip(zi.filename, f"файл больше {MAX_FILE_BYTES >> 20} МБ")
                    continue
                try:
                    with zf.open(zi) as src:
                        self._take(src, zi.filename, depth)
                except IntakeError:
                    raise
                except RuntimeError:                            # encrypted member the flag did not reveal
                    raise IntakeError(MSG_PASSWORD)
                except (zipfile.BadZipFile, OSError, EOFError, zlib.error, NotImplementedError):
                    self.skip(zi.filename, "файл в архиве повреждён")

    def _tar(self, path: Path, display: str, depth: int) -> None:
        declared = 0
        try:
            with tarfile.open(path, "r:*") as tf:
                for ti in tf:                                   # streaming: no full member list in memory
                    if not ti.isreg():
                        if ti.issym() or ti.islnk() or ti.isdev():
                            if not _is_junk(ti.name):
                                self.skip(ti.name, "ссылка или служебный файл")
                        continue
                    if _is_junk(ti.name):
                        continue
                    why = prefilter(ti.name, ti.size)
                    if why:                                     # never read: tarfile seeks past the data
                        self.skip(ti.name, why)
                        continue
                    declared += ti.size
                    if declared > MAX_TOTAL_BYTES:
                        raise IntakeError(f"Архив слишком большой после распаковки (больше {MAX_TOTAL_BYTES >> 20} МБ) — "
                                          "пришлите только Title Deed или Oqood.")
                    self.budget.member()
                    if ti.size > MAX_FILE_BYTES:
                        self.skip(ti.name, f"файл больше {MAX_FILE_BYTES >> 20} МБ")
                        continue
                    check_disk(self.workdir, ti.size)
                    src = tf.extractfile(ti)
                    if src is None:
                        continue
                    with src:
                        self._take(src, ti.name, depth)
        except IntakeError:
            raise
        except (tarfile.TarError, EOFError, OSError, zlib.error):
            raise IntakeError(MSG_BAD_ARCHIVE)

    def _external_archive(self, path: Path, kind: str, display: str, depth: int) -> None:
        sevenz = _which("7z", "7za", "7zz")
        if kind == "rar":
            tool = [(n, p) for n, p in (("unrar", _which("unrar")), ("7z", sevenz), ("bsdtar", _which("bsdtar"))) if p]
        else:
            tool = [(n, p) for n, p in (("7z", sevenz), ("bsdtar", _which("bsdtar"))) if p]
        if not tool:
            raise IntakeError(MSG_NO_TOOL)
        name, exe = tool[0]
        sandbox = Path(tempfile.mkdtemp(prefix="x_", dir=str(self.workdir)))
        try:
            if name == "7z":
                self._precheck_7z(exe, path)
                cmd = [exe, "x", "-y", "-bd", "-bso0", "-bse1", "-p", f"-o{sandbox}", str(path),
                       *[f"-xr!*.{e}" for e in sorted(VIDEO_EXT)]]
            elif name == "unrar":
                cmd = [exe, "x", "-y", "-idq", "-p-", "-ep", str(path), f"{sandbox}/",
                       *[f"-x*.{e}" for e in sorted(VIDEO_EXT)]]
            else:
                cmd = [exe, "-x", "-f", str(path), "-C", str(sandbox)]
            check_disk(self.workdir, MAX_FILE_BYTES)
            rc, out = _run(_fsize_limited(cmd), ARCHIVE_TIMEOUT_S, cwd=str(sandbox))
            if rc != 0:
                if re.search(r"password|encrypted|wrong pass", out, re.I):
                    raise IntakeError(MSG_PASSWORD)
                raise IntakeError(MSG_BAD_ARCHIVE)
            files = []
            for root, dirs, names in os.walk(sandbox, followlinks=False):
                for fn in names:
                    full = Path(root) / fn
                    rel = str(full.relative_to(sandbox))
                    if full.is_symlink() or not full.is_file():
                        continue
                    if _is_junk(rel):
                        continue
                    files.append((full, rel))
            for full, rel in sorted(files, key=lambda t: t[1]):
                self.budget.member()
                size = full.stat().st_size
                if size > MAX_FILE_BYTES:
                    self.skip(rel, f"файл больше {MAX_FILE_BYTES >> 20} МБ")
                    continue
                self.budget.add(size)
                raw = self._new_path(rel, ".bin")
                shutil.move(str(full), raw)
                try:
                    self.add_file(raw, safe_name(rel), rel, depth + 1)
                finally:
                    raw.unlink(missing_ok=True)
        finally:
            shutil.rmtree(sandbox, ignore_errors=True)

    def _precheck_7z(self, exe: str, path: Path) -> None:
        """`7z l -slt`: refuse bombs / encrypted archives before anything is written."""
        rc, out = _run([exe, "l", "-slt", "-p", str(path)], ARCHIVE_TIMEOUT_S)
        if re.search(r"Encrypted = \+", out) or (rc != 0 and re.search(r"password|encrypted", out, re.I)):
            raise IntakeError(MSG_PASSWORD)
        if rc != 0:
            raise IntakeError(MSG_BAD_ARCHIVE)
        sizes = [int(m) for m in re.findall(r"^Size = (\d+)$", out, re.M)]
        if len(sizes) > MAX_MEMBERS * 20:
            raise IntakeError(f"В архиве слишком много файлов (больше {MAX_MEMBERS}) — "
                              "пришлите только Title Deed или Oqood.")
        if sum(sizes) > MAX_TOTAL_BYTES - self.budget.total:
            raise IntakeError(f"Архив слишком большой после распаковки (больше {MAX_TOTAL_BYTES >> 20} МБ) — "
                              "пришлите только Title Deed или Oqood.")


def _move_or_copy(src: Path, dest: Path, keep: bool = False) -> None:
    if keep:
        shutil.copyfile(src, dest)
    else:
        shutil.move(str(src), dest)


# ---------------------------------------------------------------- format helpers

class _Stripper(html.parser.HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "head"):
            self._skip += 1
        elif tag in ("p", "br", "div", "tr", "li", "h1", "h2", "h3", "h4", "table"):
            self.parts.append("\n")
        elif tag in ("td", "th"):
            self.parts.append("\t")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "head") and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)


def html_to_text(src: str) -> str:
    p = _Stripper()
    try:
        p.feed(src)
        p.close()
    except Exception:  # noqa: BLE001 - malformed html: take what we got
        pass
    text = "".join(p.parts)
    return re.sub(r"\n\s*\n+", "\n", re.sub(r"[ \t]+", " ", text)).strip()


_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def docx_extract(path: Path, ctx: Optional[_Intake] = None) -> tuple[str, list[tuple[str, bytes]]]:
    """Text of word/document.xml (+ embedded jpg/png), stdlib only. Raises on a broken file."""
    media: list[tuple[str, bytes]] = []
    with zipfile.ZipFile(path) as zf:
        if any(zi.flag_bits & 0x1 for zi in zf.infolist()):
            raise ValueError("encrypted")
        zi = zf.getinfo("word/document.xml")
        if zi.file_size > MAX_FILE_BYTES:
            raise ValueError("too big")
        with zf.open(zi) as fh:
            data = fh.read(MAX_FILE_BYTES + 1)
        if len(data) > MAX_FILE_BYTES:
            raise ValueError("too big")
        for m in zf.infolist():
            if len(media) >= 5:
                break
            if m.filename.startswith("word/media/") and m.file_size <= MAX_FILE_BYTES:
                with zf.open(m) as fh:
                    blob = fh.read(MAX_FILE_BYTES + 1)
                if len(blob) > MAX_FILE_BYTES:
                    continue
                if blob.startswith(b"\x89PNG"):
                    media.append(("png", blob))
                elif blob.startswith(b"\xff\xd8\xff"):
                    media.append(("jpg", blob))
    if b"<!ENTITY" in data or b"<!DOCTYPE" in data:           # no entity tricks in untrusted XML
        raise ValueError("doctype not allowed")
    root = ET.fromstring(data)
    lines = []
    for p in root.iter(_W + "p"):
        buf = []
        for el in p.iter():
            if el.tag == _W + "t" and el.text:
                buf.append(el.text)
            elif el.tag == _W + "tab":
                buf.append("\t")
            elif el.tag == _W + "br":
                buf.append("\n")
        line = "".join(buf).strip()
        if line:
            lines.append(line)
    return "\n".join(lines), media


def pdf_page_count(path: Path) -> Optional[int]:
    """Rough page count: occurrences of '/Type /Page' (not /Pages), scanned in chunks. None if unknown."""
    rx = re.compile(rb"/Type\s*/Page(?![a-zA-Z])")
    n, tail = 0, b""
    try:
        with open(path, "rb") as fh:
            while True:
                chunk = fh.read(1 << 20)
                if not chunk:
                    break
                buf = tail + chunk
                n += sum(1 for m in rx.finditer(buf) if m.end() > len(tail))
                tail = buf[-24:]
    except OSError:
        return None
    return n or None


def image_size(path: Path, kind: str) -> tuple[Optional[int], Optional[int]]:
    """Pixel size from the header, stdlib only (png/gif/jpeg); (None, None) when unknown."""
    try:
        with open(path, "rb") as fh:
            head = fh.read(32)
            if kind == "png" and len(head) >= 24:
                return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")
            if kind == "gif" and len(head) >= 10:
                return int.from_bytes(head[6:8], "little"), int.from_bytes(head[8:10], "little")
            if kind == "jpg":
                fh.seek(2)
                while True:
                    b = fh.read(1)
                    while b and b != b"\xff":
                        b = fh.read(1)
                    while b == b"\xff":
                        b = fh.read(1)
                    if not b:
                        return None, None
                    marker = b[0]
                    seg = fh.read(2)
                    if len(seg) < 2:
                        return None, None
                    ln = int.from_bytes(seg, "big")
                    if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                        d = fh.read(5)
                        return int.from_bytes(d[3:5], "big"), int.from_bytes(d[1:3], "big")
                    fh.seek(ln - 2, 1)
    except (OSError, IndexError):
        pass
    return None, None


# ---------------------------------------------------------------- public API

def prepare_many(items: Iterable, workdir) -> IntakeResult:
    """items: paths or (path, original_name) pairs, e.g. all files of a Telegram album.
    Raises IntakeError for a refused archive (password, bomb, too many files, no unpacker)."""
    work = Path(workdir)
    work.mkdir(parents=True, exist_ok=True)
    it = _Intake(work)
    pairs = []
    for x in items:
        p, nm = (x if isinstance(x, (tuple, list)) else (x, None))
        pairs.append((Path(p), nm or Path(p).name))
    for p, nm in pairs:
        # the upload is used in place (no copy of a possibly huge file); its owner deletes it afterwards
        it.add_file(p, safe_name(nm), nm, 0)
    it.res.candidates = rank(it.res.candidates)
    return it.res


def prepare(path, workdir, display_name: Optional[str] = None) -> IntakeResult:
    """One file (maybe an archive) -> candidates Claude can read directly."""
    return prepare_many([(path, display_name)], workdir)


# ---------------------------------------------------------------- messages

def _plural(n: int, one: str, few: str, many: str) -> str:
    n = abs(int(n))
    if n % 10 == 1 and n % 100 != 11:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


def describe(res: IntakeResult) -> str:
    """'Получено: 1 PDF, 14 фото, 2 файла не открыто' — counts only, no file names."""
    pdfs = sum(1 for c in res.candidates if c.kind == "pdf")
    imgs = sum(1 for c in res.candidates if c.kind == "image")
    txts = sum(1 for c in res.candidates if c.kind == "text")
    parts = []
    if pdfs:
        parts.append(f"{pdfs} PDF")
    if imgs:
        parts.append(f"{imgs} фото")
    if txts:
        parts.append(f"{txts} {_plural(txts, 'текстовый документ', 'текстовых документа', 'текстовых документов')}")
    if res.skipped:
        n = len(res.skipped)
        parts.append(f"{n} {_plural(n, 'файл', 'файла', 'файлов')} не открыто")
    return "Получено: " + (", ".join(parts) if parts else "ничего подходящего") + "."


def no_candidates_message(res: IntakeResult) -> str:
    if not res.skipped:
        return "В присланном нет файлов, которые можно прочитать. Пришлите Oqood или Title Deed — PDF, фото, Word или архив ZIP."
    lines = [f"• {s.name}: {s.reason}" for s in res.skipped[:5]]
    more = len(res.skipped) - 5
    if more > 0:
        lines.append(f"• … и ещё {more}")
    return ("Не удалось открыть ни один файл:\n" + "\n".join(lines) +
            "\nПришлите Oqood или Title Deed — PDF, фото, Word или архив ZIP.")


_KIND_RU = {"floor_plan": ("планировка", "планировки", "планировок"), "spa": ("SPA", "SPA", "SPA"),
            "photo": ("фото", "фото", "фото"), "other": ("файл", "файла", "файлов")}


def summarize_other(counts: dict, skipped: int = 0) -> str:
    """'планировка, SPA, 14 фото, ещё 3 файла' from {kind: n}; empty string when nothing else was sent."""
    parts = []
    for kind in ("floor_plan", "spa", "photo", "other"):
        n = int(counts.get(kind, 0))
        if n <= 0:
            continue
        one, few, many = _KIND_RU[kind]
        if kind == "photo":
            parts.append(f"{n} фото")
        elif kind == "spa":
            parts.append("SPA" if n == 1 else f"SPA ×{n}")
        elif kind == "other":
            parts.append(f"ещё {n} {_plural(n, one, few, many)}")
        else:
            parts.append(one if n == 1 else f"{n} {_plural(n, one, few, many)}")
    if skipped > 0:
        parts.append(f"{skipped} {_plural(skipped, 'файл', 'файла', 'файлов')} другого формата")
    return ", ".join(parts)

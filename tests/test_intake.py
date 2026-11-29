import io
import json
import os
import tarfile
import zipfile
from pathlib import Path

import pytest

from appraiser import config, extract, intake, llm, pipeline
from appraiser.extract import ExtractError, NotADocument
from tests.test_extract import FIX

PDF = b"%PDF-1.4\n1 0 obj<</Type/Page>>endobj\n%%EOF\n" + b"x" * 200
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 100
JPG = b"\xff\xd8\xff\xe0" + b"\x00" * 100
HEIC = b"\x00\x00\x00\x18ftypheic" + b"\x00" * 100
MP4 = b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 100


def zip_bytes(members, compress=zipfile.ZIP_DEFLATED):
    bio = io.BytesIO()
    with zipfile.ZipFile(bio, "w", compress) as zf:
        for name, data in members:
            zf.writestr(name, data)
    return bio.getvalue()


def write(tmp_path, name, data):
    p = tmp_path / name
    p.write_bytes(data)
    return p


@pytest.fixture(autouse=True)
def no_helpers(monkeypatch):
    """Tests never depend on converters installed on the machine."""
    monkeypatch.setattr(intake.shutil, "which", lambda name: None)


def prep(tmp_path, data, name="pack.zip"):
    f = write(tmp_path, name, data)
    work = tmp_path / "work"
    return intake.prepare(f, work, name)


def test_zip_ranks_title_deed_first_and_photos_last(tmp_path):
    data = zip_bytes([("Photos/IMG_0001.jpg", JPG), ("Photos/IMG_0002.jpg", JPG), ("SPA.pdf", PDF),
                      ("floor plan.png", PNG), ("Title Deed 708.pdf", PDF), ("notes.txt", b"hello"),
                      ("__MACOSX/._x.pdf", PDF), (".DS_Store", b"x"), ("Thumbs.db", b"x")])
    res = prep(tmp_path, data)
    names = [c.name for c in res.candidates]
    assert names[0] == "Title Deed 708.pdf" and res.from_archive
    assert names[-1].startswith("IMG_") and names[-2].startswith("IMG_")
    assert len(names) == 6 and not res.skipped            # junk is ignored silently


def test_job_dir_removed_on_success_and_on_exception(tmp_path):
    inbox = tmp_path / "inbox"
    with intake.job_dir(inbox) as d:
        (d / "a.txt").write_text("owner data")
        assert d.parent == inbox.resolve() and d.name.startswith("job_")
    assert not list(inbox.iterdir())
    with pytest.raises(RuntimeError):
        with intake.job_dir(inbox) as d:
            (d / "a.txt").write_text("owner data")
            raise RuntimeError("boom")
    assert not list(inbox.iterdir())


def test_zip_slip_cannot_escape(tmp_path):
    work = tmp_path / "deep" / "work"
    f = write(tmp_path, "p.zip", zip_bytes([("../../evil.pdf", PDF), ("/abs/evil2.pdf", PDF),
                                            ("..\\..\\evil3.pdf", PDF)]))
    res = intake.prepare(f, work, "p.zip")
    assert len(res.candidates) == 3
    for c in res.candidates:
        assert c.path.resolve().parent == work.resolve()
    assert not (tmp_path / "evil.pdf").exists() and not (tmp_path.parent / "evil.pdf").exists()
    assert not Path("/abs/evil2.pdf").exists()
    assert sorted(p.name for p in tmp_path.iterdir()) == ["deep", "p.zip"]


def test_zip_bomb_total_size_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(intake, "MAX_TOTAL_BYTES", 10_000)
    data = zip_bytes([("a.pdf", PDF + b"\0" * 6000), ("b.pdf", PDF + b"\0" * 6000)])
    with pytest.raises(intake.IntakeError, match="слишком большой после распаковки"):
        prep(tmp_path, data)


def test_compression_ratio_guard(tmp_path, monkeypatch):
    monkeypatch.setattr(intake, "RATIO_MIN_BYTES", 1000)
    monkeypatch.setattr(intake, "MAX_RATIO", 50)
    with pytest.raises(intake.IntakeError, match="сжатия"):
        prep(tmp_path, zip_bytes([("a.pdf", PDF + b"\0" * 200_000)]))


def test_too_many_members_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(intake, "MAX_MEMBERS", 3)
    with pytest.raises(intake.IntakeError, match="слишком много файлов"):
        prep(tmp_path, zip_bytes([(f"{i}.pdf", PDF) for i in range(5)]))


def test_oversize_member_skipped_with_reason(tmp_path, monkeypatch):
    monkeypatch.setattr(intake, "MAX_FILE_BYTES", 1000)
    res = prep(tmp_path, zip_bytes([("big.pdf", PDF + b"\0" * 5000), ("deed.pdf", PDF[:100])]))
    assert [c.name for c in res.candidates] == ["deed.pdf"]
    assert res.skipped[0].name == "big.pdf" and "больше" in res.skipped[0].reason


def test_streaming_cap_enforced_even_if_header_lies(tmp_path, monkeypatch):
    monkeypatch.setattr(intake, "MAX_FILE_BYTES", 1000)
    it = intake._Intake(tmp_path)
    dest = tmp_path / "x.bin"
    with pytest.raises(intake.IntakeError, match="больше, чем заявлено"):
        it._copy_limited(io.BytesIO(b"a" * 5000), dest)
    assert not dest.exists()
    monkeypatch.setattr(intake, "MAX_FILE_BYTES", 10_000)
    monkeypatch.setattr(intake, "MAX_TOTAL_BYTES", 1500)
    it = intake._Intake(tmp_path)
    with pytest.raises(intake.IntakeError, match="слишком большой"):
        it._copy_limited(io.BytesIO(b"a" * 2000), dest)


def test_encrypted_zip_detected(tmp_path):
    raw = bytearray(zip_bytes([("deed.pdf", PDF)]))
    i = raw.index(b"PK\x01\x02")
    raw[i + 8] |= 1                                       # general purpose flag bit 0 = encrypted
    with pytest.raises(intake.IntakeError, match="Архив с паролем"):
        prep(tmp_path, bytes(raw))


def test_nested_zip_one_level(tmp_path):
    inner = zip_bytes([("Title Deed.pdf", PDF)])
    res = prep(tmp_path, zip_bytes([("inner.zip", inner), ("a.jpg", JPG)]))
    assert {c.name for c in res.candidates} == {"Title Deed.pdf", "a.jpg"}
    deep = zip_bytes([("l1.zip", zip_bytes([("l2.zip", zip_bytes([("deed.pdf", PDF)]))]))])
    res = prep(tmp_path, deep)
    assert not res.candidates and "глубже одного уровня" in res.skipped[0].reason


def test_wrong_or_missing_extension_detected_by_magic(tmp_path):
    work = tmp_path / "w"
    items = [(write(tmp_path, "deed.dat", PDF), "deed.dat"), (write(tmp_path, "photo", PNG), "photo"),
             (write(tmp_path, "scan.pdf", JPG), "scan.pdf")]
    res = intake.prepare_many(items, work)
    kinds = sorted((c.path.suffix, c.kind) for c in res.candidates)
    assert kinds == [(".jpg", "image"), (".pdf", "pdf"), (".png", "image")]
    assert intake.detect(write(tmp_path, "x.bin", b"RIFF\0\0\0\0WEBPVP8 ")) == "webp"


def docx_bytes(paragraphs):
    body = "".join(f"<w:p><w:r><w:t>{p}</w:t></w:r></w:p>" for p in paragraphs)
    xml = ('<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
           f"<w:body>{body}</w:body></w:document>")
    return zip_bytes([("[Content_Types].xml", "<Types/>"), ("word/document.xml", xml)])


def test_docx_text_extracted(tmp_path):
    res = prep(tmp_path, docx_bytes(["Title Deed", "Unit 4506 Area 101.82"]), "letter.docx")
    assert len(res.candidates) == 1 and res.candidates[0].kind == "text"
    assert "Unit 4506 Area 101.82" in res.candidates[0].path.read_text()


def test_docx_with_entity_refused(tmp_path):
    xml = '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa">]><w:document xmlns:w="urn:x"/>'
    data = zip_bytes([("[Content_Types].xml", "<Types/>"), ("word/document.xml", xml)])
    res = prep(tmp_path, data, "x.docx")
    assert not res.candidates and "не открывается" in res.skipped[0].reason


def test_unsupported_only_archive_gives_clear_message(tmp_path, monkeypatch):
    writes = []
    orig = intake._Intake._copy_limited
    monkeypatch.setattr(intake._Intake, "_copy_limited", lambda self, s, d: writes.append(d.name) or orig(self, s, d))
    res = prep(tmp_path, zip_bytes([("tour.mp4", MP4), ("clip.MOV", MP4), ("data.bin", b"\x01\x02\x03")]))
    assert not res.candidates and len(res.skipped) == 3
    assert writes == ["001_data.bin"] or len(writes) == 1       # video members were never written
    msg = intake.no_candidates_message(res)
    assert "tour.mp4" in msg and "не распаковывались" in msg and "ZIP" in msg


def test_selective_extraction_skips_video_without_writing_tar(tmp_path, monkeypatch):
    bio = io.BytesIO()
    with tarfile.open(fileobj=bio, mode="w:gz") as tf:
        for name, data in (("deed.pdf", PDF), ("tour.mp4", MP4 * 10)):
            ti = tarfile.TarInfo(name)
            ti.size = len(data)
            tf.addfile(ti, io.BytesIO(data))
        ln = tarfile.TarInfo("link.pdf")
        ln.type = tarfile.SYMTYPE
        ln.linkname = "/etc/passwd"
        tf.addfile(ln)
    written = []
    orig = intake._Intake._copy_limited
    monkeypatch.setattr(intake._Intake, "_copy_limited", lambda self, s, d: written.append(d.name) or orig(self, s, d))
    res = prep(tmp_path, bio.getvalue(), "pack.tgz")
    assert [c.name for c in res.candidates] == ["deed.pdf"] and len(written) == 1
    reasons = {s.name: s.reason for s in res.skipped}
    assert reasons["tour.mp4"] == intake.MSG_VIDEO_SKIPPED and "ссылка" in reasons["link.pdf"]


def test_heic_without_converter_skipped_with_reason(tmp_path):
    res = prep(tmp_path, HEIC, "IMG_1.heic")
    assert not res.candidates and "HEIC на сервере пока не открывается — пришлите JPG или PDF" in res.skipped[0].reason


def test_heic_with_converter(tmp_path, monkeypatch):
    monkeypatch.setattr(intake.shutil, "which", lambda n: "/usr/bin/magick" if n == "magick" else None)
    seen = []

    def fake_run(cmd, timeout, env=None, cwd=None):
        seen.append(cmd)
        Path(cmd[-1].replace("%d", "0")).write_bytes(JPG)
        return 0, ""
    monkeypatch.setattr(intake, "_run", fake_run)
    res = prep(tmp_path, HEIC, "IMG_1.heic")
    assert len(res.candidates) == 1 and res.candidates[0].path.suffix == ".jpg" and seen


def test_office_needs_libreoffice(tmp_path, monkeypatch):
    ole = b"\xd0\xcf\x11\xe0" + b"\0" * 100
    res = prep(tmp_path, ole, "old.doc")
    assert not res.candidates and "пришлите PDF" in res.skipped[0].reason
    monkeypatch.setattr(intake.shutil, "which", lambda n: "/usr/bin/libreoffice" if n == "libreoffice" else None)
    cmds = []

    def fake_run(cmd, timeout, env=None, cwd=None):
        cmds.append((cmd, env))
        out = Path(cmd[cmd.index("--outdir") + 1])
        (out / "in.pdf").write_bytes(PDF)
        return 0, ""
    monkeypatch.setattr(intake, "_run", fake_run)
    res = prep(tmp_path, ole, "old.doc")
    cmd, env = cmds[0]
    assert res.candidates[0].kind == "pdf" and "--headless" in cmd
    assert any(a.startswith("-env:UserInstallation=file://") for a in cmd) and "HOME" in env


def test_rar_without_tool_message(tmp_path):
    res_err = None
    try:
        prep(tmp_path, b"Rar!\x1a\x07\x01\x00" + b"\0" * 50, "pack.rar")
    except intake.IntakeError as e:
        res_err = str(e)
    assert res_err and "ZIP" in res_err


def test_rar_with_7z_runs_sandboxed(tmp_path, monkeypatch):
    monkeypatch.setattr(intake.shutil, "which", lambda n: "/usr/bin/7z" if n == "7z" else None)
    calls = []

    def fake_run(cmd, timeout, env=None, cwd=None):
        calls.append(cmd)
        if "l" in cmd[:2]:
            return 0, "Size = 100\nSize = 200\n"
        out = next(a for a in cmd if a.startswith("-o"))[2:]
        Path(out, "Title Deed.pdf").write_bytes(PDF)
        os.symlink("/etc/passwd", Path(out, "evil.pdf"))
        return 0, ""
    monkeypatch.setattr(intake, "_run", fake_run)
    res = prep(tmp_path, b"Rar!\x1a\x07\x01\x00" + b"\0" * 50, "pack.rar")
    assert [c.name for c in res.candidates] == ["Title Deed.pdf"]
    assert any(a.startswith("-xr!*.mp4") for a in calls[1])


def test_free_disk_refusal(tmp_path, monkeypatch):
    class U:
        free = 1000
    monkeypatch.setattr(intake.shutil, "disk_usage", lambda p: U)
    with pytest.raises(intake.IntakeError, match="не хватает места"):
        prep(tmp_path, zip_bytes([("deed.pdf", PDF + b"\0" * 2000)]))


def test_id_documents_are_never_read(tmp_path):
    res = prep(tmp_path, zip_bytes([("Passport.pdf", PDF), ("Emirates ID.jpg", JPG), ("deed.pdf", PDF)]))
    assert [c.name for c in res.candidates] == ["deed.pdf"] and len(res.skipped) == 2


def test_big_pdf_shrunk_or_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(intake, "BIG_PDF_BYTES", 500)
    big = PDF + b"\0" * 2000
    res = prep(tmp_path, big, "scan.pdf")
    assert not res.candidates and "PDF слишком большой" in res.skipped[0].reason
    monkeypatch.setattr(intake.shutil, "which", lambda n: "/usr/bin/pdftoppm" if n == "pdftoppm" else None)

    def fake_run(cmd, timeout, env=None, cwd=None):
        Path(cmd[-1] + "-1.jpg").write_bytes(JPG)
        return 0, ""
    monkeypatch.setattr(intake, "_run", fake_run)
    res = prep(tmp_path, big, "scan.pdf")
    assert len(res.candidates) == 1 and res.candidates[0].kind == "image" and "первые" in res.notes[0]


def test_big_image_needs_helper(tmp_path, monkeypatch):
    monkeypatch.setattr(intake, "BIG_IMAGE_BYTES", 500)
    big = JPG + b"\0" * 2000
    res = prep(tmp_path, big, "scan.jpg")
    assert not res.candidates and "нечем" in res.skipped[0].reason


def test_limits_read_from_env():
    cloud = config.load_limits({})
    assert (cloud["max_file_mb"], cloud["intake_max_total_mb"], cloud["intake_max_members"]) == (20, 150, 60)
    local = config.load_limits({"TELEGRAM_LOCAL_MODE": "1"})
    assert (local["max_file_mb"], local["intake_max_total_mb"], local["intake_max_members"]) == (2000, 4096, 300)
    custom = config.load_limits({"MAX_FILE_MB": "50", "INTAKE_MAX_MEMBERS": "7", "INTAKE_MAX_TOTAL_MB": "abc",
                                 "INTAKE_MAX_FILE_MB": ""})
    assert custom["max_file_mb"] == 50 and custom["intake_max_members"] == 7
    assert custom["intake_max_total_mb"] == 150 and custom["intake_max_file_mb"] == 25


# ---------------------------------------------------------------- extraction over several files

def runner_for(payload):
    seen = {}

    def runner(cmd, prompt, timeout):
        seen["cmd"], seen["prompt"] = cmd, prompt
        return 0, json.dumps({"result": json.dumps(payload) if not isinstance(payload, str) else payload}), ""
    return runner, seen


@pytest.fixture
def fake_registry(monkeypatch):
    monkeypatch.setattr(extract, "_resolve_building", lambda raw: "burj_khalifa" if "burj" in raw.lower() else None)


def pack(tmp_path):
    data = zip_bytes([("Title Deed.pdf", PDF), ("SPA.pdf", PDF), ("plan.png", PNG)] +
                     [(f"IMG_{i:04d}.jpg", JPG) for i in range(14)])
    return prep(tmp_path, data)


def test_multi_prompt_lists_all_candidates_and_source_must_be_listed(tmp_path, fake_registry):
    res = pack(tmp_path)
    base = json.loads(FIX.read_text())
    deed = next(c for c in res.candidates if c.name == "Title Deed.pdf")
    plan = next(c for c in res.candidates if c.name == "plan.png")
    payload = dict(base, source_file=str(deed.path.resolve()),
                   other_files=[{"file": str(plan.path.resolve()), "kind": "floor_plan"},
                                {"file": "/etc/passwd", "kind": "photo"}, {"file": str(plan.path), "kind": "bogus"}])
    runner, seen = runner_for(payload)
    card = extract.extract_from_candidates(res.candidates, tmp_path / "work", runner=runner)
    listed = res.candidates[:intake.MAX_LLM_FILES]
    assert len(listed) == 12 and all(str(c.path.resolve()) in seen["prompt"] for c in listed)
    assert str(res.candidates[-1].path.resolve()) not in seen["prompt"]
    assert "--add-dir" in seen["cmd"] and "Read" in " ".join(seen["cmd"])
    assert card.source_file == "Title Deed.pdf" and card.unit_number == "4506"
    s = card.evidence["other_files"]
    assert "планировка" in s and "фото" in s and "SPA" in s


@pytest.mark.parametrize("src", ["/etc/passwd", None, "", 5, "../x.pdf"])
def test_multi_rejects_source_outside_candidates(tmp_path, fake_registry, src):
    res = pack(tmp_path)
    payload = dict(json.loads(FIX.read_text()), source_file=src, other_files=[])
    runner, _ = runner_for(payload)
    with pytest.raises(ExtractError, match="какого файла"):
        extract.extract_from_candidates(res.candidates, tmp_path / "work", runner=runner)


def test_multi_no_document_found_lists_received(tmp_path, fake_registry, monkeypatch):
    f = write(tmp_path, "pack.zip", zip_bytes([("a.jpg", JPG), ("b.jpg", JPG), ("c.mp4", MP4)]))
    runner, _ = runner_for({"doc_type": "other", "source_file": None, "other_files": []})
    monkeypatch.setattr(llm, "_default_runner", runner)
    with pytest.raises(ExtractError) as ei:
        pipeline.read_document(f, ["pack.zip"], inbox=tmp_path / "inbox")
    assert "Oqood или Title Deed" in str(ei.value) and "Получено: 2 фото, 1 файл не открыто." in str(ei.value)
    assert not f.exists() and not list((tmp_path / "inbox").iterdir())


def test_read_document_cleans_up_when_extraction_crashes(tmp_path, fake_registry, monkeypatch):
    f = write(tmp_path, "pack.zip", zip_bytes([("a.pdf", PDF), ("b.pdf", PDF)]))

    def boom(*a, **k):
        raise RuntimeError("crash")
    monkeypatch.setattr(pipeline, "extract_from_candidates", boom)
    with pytest.raises(RuntimeError):
        pipeline.read_document(f, ["pack.zip"], inbox=tmp_path / "inbox")
    assert not f.exists() and not list((tmp_path / "inbox").iterdir())


def test_single_candidate_uses_single_file_path_and_answer_lines(tmp_path, fake_registry, monkeypatch):
    f = write(tmp_path, "pack.zip", zip_bytes([("Title Deed 708.pdf", PDF), ("tour.mp4", MP4)]))
    got = {}

    def single(path):
        got["path"] = path
        return extract.card_from_llm_text(FIX.read_text())
    monkeypatch.setattr(pipeline, "extract_unit_card", single)
    card = pipeline.read_document(f, ["pack.zip"], inbox=tmp_path / "inbox")
    assert card.source_file == "Title Deed 708.pdf" and "1 файл другого формата" in card.evidence["other_files"]
    assert card.evidence["package"] == "archive"
    assert any("Видео" in w for w in card.extraction_warnings)


def test_answer_shows_file_and_honest_other_files_line_and_passes_gate():
    from appraiser import render
    from tests.test_render import card, ok
    c = card(source_file="Title Deed 1,234,567 AED.pdf",
             evidence={"other_files": "планировка, SPA, 14 фото", "package": "archive"})
    e = ok(unit=c)
    text = render.render_answer(e)
    assert "• Файл: Title Deed" in text and "1,234,567" not in text
    assert "В архиве также: планировка, SPA, 14 фото — пока не учитываются в расчёте" in text
    assert render.validate_answer(text, e) == []

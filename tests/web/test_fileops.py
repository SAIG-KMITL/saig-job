from __future__ import annotations

import base64
import os
import zipfile
from types import SimpleNamespace
from typing import Any

import pytest

from saig_job.web.fileops import MAX_READ_BYTES, OPERATIONS, FileError

# ============================
# Helpers
# ============================


@pytest.fixture
def env(tmp_path):
    home = tmp_path / "home" / "alice"
    jobs = tmp_path / "jobs" / "alice"
    outside = tmp_path / "outside"
    for folder in (home, jobs, outside):
        folder.mkdir(parents=True)
    return SimpleNamespace(home=str(home), jobs=str(jobs), outside=str(outside), roots=[str(home), str(jobs)])


def run(name: str, **params: Any) -> Any:
    return OPERATIONS[name](**params)


def assert_error(code: str, name: str, **params: Any) -> None:
    with pytest.raises(FileError) as info:
        run(name, **params)
    assert info.value.code == code


# ============================
# Read and write
# ============================


def test_list_reports_files_dirs_and_links(env):
    os.mkdir(os.path.join(env.home, "sub"))
    with open(os.path.join(env.home, "a.txt"), "w") as handle:
        handle.write("hi")
    os.symlink(env.outside, os.path.join(env.home, "link"))

    reply = run("list", path=env.home, roots=env.roots)
    types = {entry["name"]: entry["type"] for entry in reply["entries"]}

    assert types == {"a.txt": "file", "sub": "dir", "link": "link"}


def test_read_returns_text_and_mtime(env):
    path = os.path.join(env.home, "note.md")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("hello")

    reply = run("read", path=path, roots=env.roots)

    assert reply["text"] == "hello"
    assert reply["mtime"] == os.stat(path).st_mtime


def test_read_rejects_large_and_binary(env):
    big = os.path.join(env.home, "big.txt")
    with open(big, "wb") as handle:
        handle.truncate(MAX_READ_BYTES + 1)
    binary = os.path.join(env.home, "bin.dat")
    with open(binary, "wb") as handle:
        handle.write(b"\xff\xfe\x00")

    assert_error("too_large", "read", path=big, roots=env.roots)
    assert_error("not_text", "read", path=binary, roots=env.roots)


def test_write_checks_expected_mtime(env):
    path = os.path.join(env.home, "w.txt")
    first = run("write", path=path, text="one", expected_mtime=None, roots=env.roots)
    second = run("write", path=path, text="two", expected_mtime=first["mtime"], roots=env.roots)

    assert second["mtime"] >= first["mtime"]
    assert run("read", path=path, roots=env.roots)["text"] == "two"
    assert_error("conflict", "write", path=path, text="three", expected_mtime=first["mtime"] - 10, roots=env.roots)
    assert_error("conflict", "write", path=path + ".new", text="x", expected_mtime=1.0, roots=env.roots)


# ============================
# Tree operations
# ============================


def test_mkdir_rename_copy_delete(env):
    folder = os.path.join(env.home, "dir")
    run("mkdir", path=folder, roots=env.roots)
    run("write", path=os.path.join(folder, "f.txt"), text="data", expected_mtime=None, roots=env.roots)

    renamed = os.path.join(env.home, "renamed")
    run("rename", src=folder, dst=renamed, roots=env.roots)
    copied = os.path.join(env.home, "copy")
    run("copy", src=renamed, dst=copied, roots=env.roots)
    run("delete", paths=[renamed], roots=env.roots)

    assert not os.path.exists(folder)
    assert os.path.isfile(os.path.join(copied, "f.txt"))
    assert not os.path.exists(renamed)


def test_tree_operations_refuse_existing_targets(env):
    first = os.path.join(env.home, "first")
    second = os.path.join(env.home, "second")
    run("mkdir", path=first, roots=env.roots)
    run("mkdir", path=second, roots=env.roots)

    assert_error("conflict", "mkdir", path=first, roots=env.roots)
    assert_error("conflict", "rename", src=first, dst=second, roots=env.roots)
    assert_error("conflict", "copy", src=first, dst=second, roots=env.roots)


def test_copy_folder_into_itself_is_bad_request(env):
    folder = os.path.join(env.home, "loop")
    run("mkdir", path=folder, roots=env.roots)

    assert_error("bad_request", "copy", src=folder, dst=os.path.join(folder, "inner"), roots=env.roots)


def test_delete_missing_path_is_not_found(env):
    assert_error("not_found", "delete", paths=[os.path.join(env.home, "nope")], roots=env.roots)


def test_stat_reports_entry(env):
    path = os.path.join(env.home, "s.txt")
    run("write", path=path, text="abc", expected_mtime=None, roots=env.roots)

    info = run("stat", path=path, roots=env.roots)

    assert info["name"] == "s.txt"
    assert info["type"] == "file"
    assert info["size"] == 3


# ============================
# Path rule
# ============================


@pytest.mark.parametrize(
    "name, params",
    [
        ("read", {"path": "relative/file.txt"}),
        ("mkdir", {"path": "rel"}),
    ],
)
def test_relative_paths_are_bad_request(env, name, params):
    assert_error("bad_request", name, roots=env.roots, **params)


def test_dotdot_escape_is_forbidden(env):
    escape = os.path.join(env.home, "..", "..", "outside", "x.txt")

    assert_error("forbidden", "write", path=escape, text="x", expected_mtime=None, roots=env.roots)


def test_absolute_other_path_is_forbidden(env):
    target = os.path.join(env.outside, "secret.txt")
    with open(target, "w") as handle:
        handle.write("secret")

    assert_error("forbidden", "read", path=target, roots=env.roots)
    assert_error("forbidden", "delete", paths=[target], roots=env.roots)


def test_symlink_out_of_root_is_forbidden(env):
    target = os.path.join(env.outside, "secret.txt")
    with open(target, "w") as handle:
        handle.write("secret")
    link = os.path.join(env.home, "leak.txt")
    os.symlink(target, link)

    assert_error("forbidden", "read", path=link, roots=env.roots)
    assert_error("forbidden", "write", path=link, text="x", expected_mtime=None, roots=env.roots)


def test_jobs_root_is_allowed(env):
    path = os.path.join(env.jobs, "job-1.log")

    run("write", path=path, text="log", expected_mtime=None, roots=env.roots)

    assert run("read", path=path, roots=env.roots)["text"] == "log"


# ============================
# Upload
# ============================


def test_upload_in_three_chunks(env):
    target = os.path.join(env.home, "deep", "dir", "data.bin")
    data = b"0123456789" * 3

    upload_id = run("upload_init", path=target, size=len(data), roots=env.roots)["upload_id"]
    for offset in (0, 10, 20):
        reply = run(
            "upload_chunk",
            upload_id=upload_id,
            offset=offset,
            data_b64=base64.b64encode(data[offset : offset + 10]).decode("ascii"),
        )
    assert reply == {"received": 30}
    assert run("upload_done", upload_id=upload_id, roots=env.roots) == {"path": target}

    with open(target, "rb") as handle:
        assert handle.read() == data
    assert [name for name in os.listdir(os.path.dirname(target)) if "saig-upload" in name] == []


def test_upload_wrong_offset_is_conflict(env):
    target = os.path.join(env.home, "u.bin")
    upload_id = run("upload_init", path=target, size=10, roots=env.roots)["upload_id"]
    run("upload_chunk", upload_id=upload_id, offset=0, data_b64=base64.b64encode(b"abcd").decode("ascii"))

    assert_error("conflict", "upload_chunk", upload_id=upload_id, offset=0, data_b64="YWFhYQ==")
    assert_error("conflict", "upload_chunk", upload_id=upload_id, offset=9, data_b64="YWFhYQ==")


def test_upload_done_with_short_data_is_bad_request(env):
    target = os.path.join(env.home, "short.bin")
    upload_id = run("upload_init", path=target, size=10, roots=env.roots)["upload_id"]
    run("upload_chunk", upload_id=upload_id, offset=0, data_b64=base64.b64encode(b"abc").decode("ascii"))

    assert_error("bad_request", "upload_done", upload_id=upload_id, roots=env.roots)
    assert not os.path.exists(target)


def test_upload_unknown_id_is_not_found(env):
    assert_error("not_found", "upload_chunk", upload_id="missing", offset=0, data_b64="")


def test_upload_abort_removes_temp_and_forgets_id(env):
    target = os.path.join(env.home, "gone.bin")
    upload_id = run("upload_init", path=target, size=10, roots=env.roots)["upload_id"]
    run("upload_chunk", upload_id=upload_id, offset=0, data_b64=base64.b64encode(b"abc").decode("ascii"))

    assert run("upload_abort", upload_id=upload_id) == {}
    assert os.listdir(env.home) == []
    assert_error("not_found", "upload_chunk", upload_id=upload_id, offset=3, data_b64="")


# ============================
# Download
# ============================


def test_read_chunk_returns_slice_and_size(env):
    path = os.path.join(env.home, "chunks.txt")
    run("write", path=path, text="abcdef", expected_mtime=None, roots=env.roots)

    reply = run("read_chunk", path=path, offset=2, size=3, roots=env.roots)

    assert base64.b64decode(reply["data"]) == b"cde"
    assert reply["size"] == 6


def test_folder_zip_contains_files_and_skips_links(env):
    folder = os.path.join(env.home, "proj")
    run("mkdir", path=folder, roots=env.roots)
    run("mkdir", path=os.path.join(folder, "inner"), roots=env.roots)
    run("write", path=os.path.join(folder, "inner", "a.txt"), text="A", expected_mtime=None, roots=env.roots)
    secret = os.path.join(env.outside, "secret.txt")
    with open(secret, "w") as handle:
        handle.write("secret")
    os.symlink(secret, os.path.join(folder, "leak"))

    temp = run("zip_dir_to_temp", path=folder, roots=env.roots)["path"]
    try:
        with zipfile.ZipFile(temp) as archive:
            names = sorted(archive.namelist())
            content = archive.read("proj/inner/a.txt").decode()
    finally:
        run("release_temp", path=temp)

    assert "proj/inner/a.txt" in names
    assert "proj/leak" not in names
    assert content == "A"
    assert not os.path.exists(temp)


def test_release_temp_refuses_arbitrary_paths(env):
    target = os.path.join(env.home, "keep.txt")
    run("write", path=target, text="keep", expected_mtime=None, roots=env.roots)

    assert_error("forbidden", "release_temp", path=target)
    assert os.path.exists(target)

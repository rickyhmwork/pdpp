from pathlib import Path
from subprocess import run
from types import SimpleNamespace

import pytest

from pdpp.automation.link_task import make_link_task
from pdpp.templates.dep_dataclass import dep_dataclass
from pdpp.utils.immediate_link import immediate_link


def build_task(project_root: Path, task_name: str, dependency_map):
    task_dir = project_root / task_name
    input_dir = task_dir / "input"
    input_dir.mkdir(parents=True, exist_ok=True)
    (input_dir / ".gitkeep").write_text("")

    return SimpleNamespace(
        target_dir=task_name,
        IN_DIR="input",
        dep_files=dependency_map,
    )


def test_import_dependencies_copy_into_input(tmp_path, monkeypatch):
    import_dir = tmp_path / "_import_"
    import_dir.mkdir()
    source = import_dir / "example.txt"
    source.write_text("original\n")

    task = build_task(
        tmp_path,
        "task_1",
        {
            "_import_": dep_dataclass(
                task_out="./",
                task_name="_import_",
                file_list=["example.txt"],
                dir_list=[],
            )
        },
    )

    monkeypatch.chdir(tmp_path)
    immediate_link(task)

    staged = tmp_path / "task_1" / "input" / "example.txt"
    assert staged.read_text() == "original\n"
    assert source.stat().st_ino != staged.stat().st_ino

    staged.write_text("changed\n")
    assert source.read_text() == "original\n"


def test_external_dependencies_copy_into_input(tmp_path, monkeypatch):
    external_dir = tmp_path / "_external_"
    external_dir.mkdir()
    source = external_dir / "example.txt"
    source.write_text("original\n")

    task = build_task(
        tmp_path,
        "task_1",
        {
            "_external_": dep_dataclass(
                task_out="./",
                task_name="_external_",
                file_list=["example.txt"],
                dir_list=[],
            )
        },
    )

    monkeypatch.chdir(tmp_path)
    immediate_link(task)

    staged = tmp_path / "task_1" / "input" / "example.txt"
    assert staged.read_text() == "original\n"
    assert source.stat().st_ino != staged.stat().st_ino

    staged.write_text("changed\n")
    assert source.read_text() == "original\n"


def test_internal_task_outputs_still_hardlink(tmp_path, monkeypatch):
    output_dir = tmp_path / "task_a" / "output"
    output_dir.mkdir(parents=True)
    source = output_dir / "example.txt"
    source.write_text("original\n")

    task = build_task(
        tmp_path,
        "task_b",
        {
            "task_a": dep_dataclass(
                task_out="output",
                task_name="task_a",
                file_list=["example.txt"],
                dir_list=[],
            )
        },
    )

    monkeypatch.chdir(tmp_path)
    immediate_link(task)

    staged = tmp_path / "task_b" / "input" / "example.txt"
    assert source.stat().st_ino == staged.stat().st_ino


def test_subproject_export_dependencies_copy_into_input(tmp_path, monkeypatch):
    export_dir = tmp_path / "nested_project" / "_export_"
    export_dir.mkdir(parents=True)
    source = export_dir / "result.txt"
    source.write_text("original\n")

    task = build_task(
        tmp_path,
        "task_1",
        {
            "nested_project": dep_dataclass(
                task_out="_export_",
                task_name="nested_project",
                file_list=["result.txt"],
                dir_list=[],
            )
        },
    )

    monkeypatch.chdir(tmp_path)
    immediate_link(task)

    staged = tmp_path / "task_1" / "input" / "result.txt"
    assert source.stat().st_ino != staged.stat().st_ino


def test_make_link_task_marks_boundary_dependencies_for_copy(tmp_path, monkeypatch):
    import_dir = tmp_path / "_import_"
    import_dir.mkdir()
    (import_dir / "example.txt").write_text("original\n")

    task = build_task(
        tmp_path,
        "task_1",
        {
            "_import_": dep_dataclass(
                task_out="./",
                task_name="_import_",
                file_list=["example.txt"],
                dir_list=[],
            )
        },
    )

    monkeypatch.chdir(tmp_path)
    doit_task = next(make_link_task(task, [], []))
    action = doit_task["actions"][0]

    assert action[1][2] is True


def test_make_link_task_marks_external_dependencies_for_copy(tmp_path, monkeypatch):
    external_dir = tmp_path / "_external_"
    external_dir.mkdir()
    (external_dir / "example.txt").write_text("original\n")

    task = build_task(
        tmp_path,
        "task_1",
        {
            "_external_": dep_dataclass(
                task_out="./",
                task_name="_external_",
                file_list=["example.txt"],
                dir_list=[],
            )
        },
    )

    monkeypatch.chdir(tmp_path)
    doit_task = next(make_link_task(task, [], []))
    action = doit_task["actions"][0]

    assert action[1][2] is True


@pytest.mark.skipif(
    run(["which", "datalad"], capture_output=True, text=True).returncode != 0,
    reason="datalad is not installed",
)
def test_annexed_imports_are_isolated_from_task_input(tmp_path, monkeypatch):
    dataset_dir = tmp_path / "dataset"
    run(["datalad", "create", str(dataset_dir)], check=True, capture_output=True, text=True)

    import_dir = dataset_dir / "_import_"
    import_dir.mkdir()
    source = import_dir / "example.bin"
    source.write_bytes(b"abc123\x00xyz")

    run(
        ["datalad", "save", "-d", str(dataset_dir), "-m", "add import", str(source)],
        check=True,
        capture_output=True,
        text=True,
    )

    task = build_task(
        dataset_dir,
        "task_1",
        {
            "_import_": dep_dataclass(
                task_out="./",
                task_name="_import_",
                file_list=["example.bin"],
                dir_list=[],
            )
        },
    )

    monkeypatch.chdir(dataset_dir)
    immediate_link(task)

    staged = dataset_dir / "task_1" / "input" / "example.bin"
    staged.write_bytes(b"changed\x00")

    assert source.read_bytes() == b"abc123\x00xyz"

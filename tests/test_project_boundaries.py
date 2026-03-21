from pathlib import Path

from click.testing import CliRunner

from pdpp.main import init
from pdpp.tasks.sub_task import SubTask
from pdpp.utils.directory_test import (
    get_dependency_tasks,
    get_pdpp_tasks,
    get_riggable_tasks,
)


def test_init_creates_external_boundary(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()

    result = runner.invoke(init)

    assert result.exit_code == 0
    assert (tmp_path / "_external_").is_dir()
    assert (tmp_path / "_external_" / ".pdpp_task.yaml").exists()


def test_external_boundary_is_a_dependency_task(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()
    runner.invoke(init)

    dependency_task_names = {task.target_dir for task in get_dependency_tasks()}
    pdpp_task_names = {task.target_dir for task in get_pdpp_tasks()}

    assert "_external_" in dependency_task_names
    assert "_external_" in pdpp_task_names


def test_external_boundary_is_riggable(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()
    runner.invoke(init)

    riggable_task_names = {task.target_dir for task in get_riggable_tasks()}

    assert "_external_" in riggable_task_names


def test_subproject_rigging_excludes_import_boundary(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()
    runner.invoke(init)

    dependency_task_names = {
        task.target_dir for task in get_dependency_tasks(SubTask(target_dir="nested"))
    }

    assert "_import_" not in dependency_task_names
    assert "_external_" in dependency_task_names


def test_init_gitignore_ignores_external_payload_only(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()
    runner.invoke(init)

    gitignore = (tmp_path / ".gitignore").read_text()

    assert "_external_/*" in gitignore
    assert "!_external_/.pdpp_task.yaml" in gitignore
    assert "!_external_/.gitkeep" in gitignore
    assert "!_external_/.xref.yaml" in gitignore
    assert "_import_/*" not in gitignore
    assert "_export_/*" not in gitignore

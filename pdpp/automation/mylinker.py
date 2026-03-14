from os import chmod, link, remove, walk
from pathlib import Path
from shutil import copy2, copytree, rmtree
from stat import S_IWUSR


def _make_writable(path: str):
    current_mode = Path(path).stat().st_mode
    chmod(path, current_mode | S_IWUSR)


def _make_tree_writable(path: str):
    _make_writable(path)

    for root, dirs, files in walk(path):
        for directory in dirs:
            _make_writable(str(Path(root) / directory))
        for filename in files:
            _make_writable(str(Path(root) / filename))


def file_linker(link_start, link_end, copy_mode: bool = False):
    try:
        if copy_mode:
            copy2(link_start, link_end)
            _make_writable(link_end)
        else:
            link(link_start, link_end)
    except FileExistsError:
        remove(link_end)
        if copy_mode:
            copy2(link_start, link_end)
            _make_writable(link_end)
        else:
            link(link_start, link_end)


def dir_linker(link_start, link_end, copy_mode: bool = False):
    copy_function = copy2 if copy_mode else link

    try:
        copytree(link_start, link_end, copy_function=copy_function)
        if copy_mode:
            _make_tree_writable(link_end)
    except FileExistsError:
        rmtree(link_end)
        copytree(link_start, link_end, copy_function=copy_function)
        if copy_mode:
            _make_tree_writable(link_end)

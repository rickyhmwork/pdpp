from dataclasses import dataclass
from posixpath import join
from typing import List


@dataclass
class dep_dataclass:
    task_out: str
    task_name: str
    file_list: List[str]
    dir_list: List[str]

    def uses_copy_staging(self) -> bool:
        # Project boundaries must remain isolated from task-local input rewrites.
        return (
            self.task_name in ["_import_", "_external_"] or self.task_out == "_export_"
        )

    def compile_targets(self):
        files: List[str] = [
            join(self.task_name, self.task_out, f) for f in self.file_list
        ]
        dirs: List[str] = [
            join(self.task_name, self.task_out, f) for f in self.dir_list
        ]

        full_list = [*files, *dirs]

        return full_list

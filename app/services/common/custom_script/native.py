"""共享脚本解释器约定；未知后缀交由系统默认程序打开。"""

import os
import sys
from pathlib import Path

from app.utils import UnsupportedPlatformError


def macos_script_interpreter(path: Path) -> str | None:
    return {
        ".py": sys.executable,
        ".sh": "/bin/bash",
        ".zsh": "/bin/zsh",
    }.get(path.suffix.lower())


def build(script_path: Path) -> list[str] | None:
    suffix = script_path.suffix.lower()
    if sys.platform == "darwin" and (
        interpreter := macos_script_interpreter(script_path)
    ):
        return [interpreter, str(script_path)]
    if suffix in {".bat", ".cmd"}:
        raise UnsupportedPlatformError("windows_batch_script")
    if suffix == ".py":
        return [sys.executable, str(script_path)]
    if suffix == ".exe":
        return [str(script_path)]
    if suffix == ".ps1":
        return [
            "pwsh",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(script_path),
        ]
    if suffix == ".js":
        return ["node", str(script_path)]
    if suffix == ".sh":
        return ["bash", str(script_path)]
    if sys.platform == "darwin":
        if os.access(script_path, os.X_OK):
            return [str(script_path)]
        raise ValueError("所选文件没有执行权限，也没有可识别的脚本解释器")
    return None

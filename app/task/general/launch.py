"""通用托管的脚本启动与旧进程清理。"""

import os
import sys
from pathlib import Path

from app.services.common.custom_script.native import macos_script_interpreter
from app.utils import ProcessInfo, ProcessManager, process


async def launch_script(
    manager: ProcessManager,
    path: Path,
    arguments: list[str],
    target: ProcessInfo | None = None,
) -> None:
    if sys.platform == "darwin" and path.is_file() and not os.access(path, os.X_OK):
        interpreter = macos_script_interpreter(path)
        if interpreter:
            await manager.open_process(
                interpreter,
                str(path),
                *arguments,
                cwd=path.parent,
                target_process=target,
            )
            return
    await manager.open_process(path, *arguments, target_process=target)


async def stop_previous_script(path: Path) -> None:
    # macOS 用户可选共享的 Python / shell 解释器作为入口。按路径全机清理会
    # 结束其他应用的解释器，当前任务自己的进程已有 ProcessManager 负责回收。
    if sys.platform != "darwin":
        await process.kill_process(path)

import os
import subprocess
import sys
from pathlib import Path

import pytest

from app.task.general.launch import launch_script, stop_previous_script
from app.utils import ProcessManager, process

pytestmark = pytest.mark.skipif(sys.platform != "darwin", reason="macOS desktop")


def test_desktop_parent_eof_reaps_backend_and_children():
    probe = """
import subprocess, sys, time
from app.utils.macos.desktop import watch_desktop_parent
watch_desktop_parent()
subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
print("ready", flush=True)
time.sleep(60)
"""
    with subprocess.Popen(
        [sys.executable, "-c", probe],
        cwd=Path(__file__).resolve().parents[2],
        start_new_session=True,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as backend:
        try:
            assert backend.stdout.readline() == b"ready\n"
            # 若孙进程仍存活并持有 stdout，communicate 会超时。
            backend.communicate(timeout=5)
            assert backend.returncode < 0
        finally:
            try:
                os.killpg(backend.pid, 9)
            except ProcessLookupError:
                pass


@pytest.mark.asyncio
async def test_general_script_uses_its_own_directory_and_process(tmp_path, monkeypatch):
    script = tmp_path / "示例 script.py"
    script.write_text(
        "from pathlib import Path\nimport sys\nPath('result').write_text(sys.argv[1])\n"
    )
    monkeypatch.setattr(process, "kill_process", lambda path: pytest.fail(str(path)))
    await stop_previous_script(Path(sys.executable))
    manager = ProcessManager()
    await launch_script(manager, script, ["完整 参数"])
    try:
        assert await manager.launched_process.wait() == 0
        assert (tmp_path / "result").read_text() == "完整 参数"
    finally:
        await manager.kill()

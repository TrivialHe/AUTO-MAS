import asyncio
import sys
from contextlib import contextmanager
from types import SimpleNamespace

import pytest

from app.models.task import TaskItem, TaskMode
from app.task.script_expander import ScriptExpander
from app.utils.macos import power


@pytest.mark.asyncio
async def test_mac_idle_hold_follows_each_running_task_through_finalization(
    monkeypatch,
):
    monkeypatch.setattr(sys, "platform", "darwin")
    held = set()

    @contextmanager
    def hold():
        token = object()
        held.add(token)
        try:
            yield
        finally:
            held.remove(token)

    monkeypatch.setattr(power, "prevent_idle_sleep", hold)
    gates = {}
    started = {}
    finished = []

    async def run_task(self):
        started[self].set()
        await gates[self].wait()
        if self.maintenance:
            raise ValueError("offline fixture")

    async def finalize(self):
        finished.append((self, len(held)))

    monkeypatch.setattr(ScriptExpander, "main_task", run_task)
    monkeypatch.setattr(ScriptExpander, "final_task", finalize)
    manager = SimpleNamespace(manager_factories={})
    tasks = []
    for mode, maintenance in [
        (TaskMode.AUTO_PROXY, False),
        (TaskMode.SCRIPT_CONFIG, True),
        (TaskMode.SCRIPT_VIEW, False),
        (TaskMode.SCRIPT_CONFIG, False),
    ]:
        info = TaskItem.build(payload={"info": {"mode": mode}})
        await info.activate()
        run = ScriptExpander(info, manager)
        run.maintenance = maintenance
        started[run], gates[run] = asyncio.Event(), asyncio.Event()
        tasks.append((run, asyncio.create_task(run.run())))
    await asyncio.gather(*(event.wait() for event in started.values()))
    assert len(held) == 2
    account, maintenance, view, config = tasks
    for run, task in [view, config]:
        gates[run].set()
        await task
        assert len(held) == 2
    account[1].cancel()
    with pytest.raises(asyncio.CancelledError):
        await account[1]
    assert len(held) == 1
    gates[maintenance[0]].set()
    await maintenance[1]
    assert isinstance(maintenance[0].error, ValueError)
    assert not held
    assert finished == [
        (view[0], 2),
        (config[0], 2),
        (account[0], 2),
        (maintenance[0], 1),
    ]

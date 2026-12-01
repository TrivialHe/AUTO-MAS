"""通过各项目的公开 macOS 运行器调度 PlayCover 任务。"""

import asyncio
import sys
from uuid import UUID

from auto_mas_core import (
    AutoProxyWorker,
    Config,
    ModeWorker,
    ScriptAdapterPlugin,
    ScriptTypeDecl,
    TaskMode,
    TaskUserItem,
    UserEntry,
    UserExpander,
    plugin_route,
)
from auto_mas_core.host.models_schema import ComboBoxItem, ComboBoxOut
from fastapi import Request

from . import m9a, maaend
from .config import PlayCoverConfig, PlayCoverUserConfig

_locks = {"M9A": asyncio.Lock(), "MaaEnd": asyncio.Lock()}


def _runtime(script: PlayCoverConfig):
    return m9a if script.project.game == "M9A" else maaend


class PlayCoverWorker(AutoProxyWorker):
    async def main_logic(self) -> None:
        if sys.platform != "darwin":
            raise ValueError("PlayCover 需要在 macOS 上运行。")
        script, user = self.expander.script_config, self.user_config
        if not isinstance(script, PlayCoverConfig) or not isinstance(
            user, PlayCoverUserConfig
        ):
            raise ValueError("请选择已配置的 PlayCover 账号。")
        await self.script_info.set_log(f"{script.project.game} · {user.task.selection}")
        async with _locks[script.project.game]:
            args = (
                script.runtime_directory(),
                user.task.selection,
                user.task.dry_run,
                script.project.timeout_minutes * 60,
            )
            if script.project.game == "M9A":
                state = Config.data_path / str(script.uid) / str(user.uid) / "m9a"
                result = await m9a.execute(*args, state=state)
            else:
                result = await maaend.execute(*args)
        await self.expander.record_user_state(
            self.user_info, status="完成", reason=result
        )


class PlayCoverExpander(UserExpander[PlayCoverConfig]):
    async def finish(self) -> None:
        await self.history.save_account_results(self.script_info)

    def build_worker(self, user: TaskUserItem, config: UserEntry | None) -> ModeWorker:
        return PlayCoverWorker(self, user, config)


class PlayCoverPlugin(ScriptAdapterPlugin):
    script_type_key = "MaaPlayCover"
    decl = ScriptTypeDecl(
        script_type=PlayCoverConfig,
        user_type=PlayCoverUserConfig,
        expander_class=PlayCoverExpander,
        supported_modes=(TaskMode.AUTO_PROXY,),
        supports_game_binding=False,
        supports_account_game_override=False,
    )

    @plugin_route("/options/tasks")
    async def available_tasks(self, request: Request) -> ComboBoxOut:
        account = UUID(request.query_params["configUid"])
        for script in Config.ScriptConfig.values():
            if (
                isinstance(script, PlayCoverConfig)
                and script.users.get(account) is not None
            ):
                choices = await asyncio.to_thread(
                    _runtime(script).choices,
                    script.runtime_directory(),
                    include_saved=True,
                )
                locale = request.query_params.get("locale", "")
                default = {
                    "en-US": "Use saved selection",
                    "ja-JP": "保存済みの設定を使用",
                }.get(locale, "使用已保存的配置")
                return ComboBoxOut(
                    data=[
                        ComboBoxItem(
                            value=name, label=default if name == "@saved" else name
                        )
                        for name in choices
                    ]
                )
        raise ValueError("所选账号不属于 PlayCover 托管。")


PLUGIN_API_VERSION = "6"
PLUGIN = PlayCoverPlugin

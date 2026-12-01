"""明日方舟 macOS 原生执行器。"""

import asyncio
from typing import Literal
from uuid import UUID

from auto_mas_core import (
    Config,
    ScriptAdapterPlugin,
    ScriptTypeDecl,
    TaskMode,
    plugin_route,
)
from auto_mas_core.host.models_schema import ComboBoxItem, ComboBoxOut
from fastapi import Request

from .config import MaaCliConfig, MaaCliUserConfig
from .worker import MaaCliExpander


class MaaCliPlugin(ScriptAdapterPlugin):
    script_type_key = "MaaCli"
    decl = ScriptTypeDecl(
        script_type=MaaCliConfig,
        user_type=MaaCliUserConfig,
        expander_class=MaaCliExpander,
        supported_modes=(TaskMode.AUTO_PROXY,),
        supports_game_binding=False,
        supports_account_game_override=False,
    )

    async def _options(
        self, request: Request, group: Literal["tasks", "profiles"]
    ) -> ComboBoxOut:
        account = UUID(request.query_params["configUid"])
        for script in Config.ScriptConfig.values():
            if (
                isinstance(script, MaaCliConfig)
                and script.users.get(account) is not None
            ):
                names = await asyncio.to_thread(script.choices, group)
                return ComboBoxOut(
                    data=[ComboBoxItem(value=name, label=name) for name in names]
                )
        raise ValueError("所选账号不属于 maa-cli 托管。")

    @plugin_route("/options/tasks")
    async def tasks(self, request: Request) -> ComboBoxOut:
        return await self._options(request, "tasks")

    @plugin_route("/options/profiles")
    async def profiles(self, request: Request) -> ComboBoxOut:
        return await self._options(request, "profiles")


PLUGIN_API_VERSION = "6"
PLUGIN = MaaCliPlugin

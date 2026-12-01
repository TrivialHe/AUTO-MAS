# Apple Silicon 桌面版

打开 `AUTO-MAS.app` 即可使用原版界面的托管、计划、队列、定时与历史页面。应用内含 Python 3.12、后端依赖和 uv。正式版使用本机回环地址，默认端口为 `36163`，配置、历史、插件数据和日志保存在 `~/Library/Application Support/AUTO-MAS/`。退出应用时会结束本次启动的后端。含密码或 Token 的配置字段使用当前用户的钥匙串保护。要从 Windows 迁移这些字段，请在原 Windows 账户里通过应用导出配置，再在 Mac 导入。

## 登录启动与任务防睡眠

在打包版的「设置 → 界面设置 → 启动与窗口」打开「登录时打开 AUTO-MAS」。若 macOS 要求批准，请在「系统设置 → 通用 → 登录项与扩展」允许 AUTO-MAS。返回应用即可看到系统的实际状态。开启「静默启动」后，登录时可从菜单栏恢复主窗口。手动打开仍显示主窗口。

运行托管或维护任务期间，AUTO-MAS 会阻止 Mac 因空闲而睡眠，屏幕仍可按系统设置熄灭。最后一项任务结束或应用退出后，系统恢复正常的空闲睡眠。Mac 上的定时队列需要应用在运行且系统已唤醒。

## PlayCover

先在 PlayCover 的对应游戏设置中启用 MaaTools，确认端口与任务配置一致。在 AUTO-MAS 的「插件中心」启用对应插件，然后新建托管、添加账号并选择要执行的任务。可在账号里勾选「仅校验配置」，从托管或队列运行，查看本次结果。

| 游戏 | AUTO-MAS 托管 | 在哪里选择任务 |
| --- | --- | --- |
| 明日方舟 | MaaCli | 安装 maa-cli、MaaCore 和资源。内置 `playcover` 配置连接 `127.0.0.1:1717`；默认 `award` 会启动游戏并领取奖励。也可在托管中指定自己的 maa-cli 配置目录。 |
| 重返未来 1999 | MaaPlayCover → M9A | 选择包含 `interface.json` 和 `M9A` 的 Mac PiCLI 发行目录，先在 PiCLI 保存 PlayCover 控制器和资源。账号可以选择一项任务，或沿用已保存的任务组。运行前打开游戏并进入任务要求的页面。 |
| 终末地 | MaaPlayCover → MaaEnd | 默认查找 `/Applications/MaaEnd.app`。先在 MaaEnd 中保存 PlayCover 实例，再从 AUTO-MAS 账号选择该实例。MXU 执行其中启用的任务和前置操作。 |

在托管设置中点击「在访达中打开配置目录」即可查看或编辑对应的上游配置。MAA 使用内置预设时，首次打开会为当前托管生成一份可编辑副本，账号页从实际文件列出任务和连接配置。M9A 打开所选 PiCLI 发行目录的 `config`，MaaEnd 打开当前用户的 MXU 配置目录。两款 MaaPlayCover 专项沿用各自保存的端口。安装与任务配置详见 [MAA 插件](../plugins/maa_cli_adapter/README.md) 和 [M9A / MaaEnd 插件](../plugins/maa_playcover_adapter/README.md)。

通用托管可运行本机可执行文件，以及 Python、Shell 脚本。Windows 模拟器、桌面分身、虚拟显示器和仅发布 Windows 可执行文件的专项有各自的平台要求。

## 安装预览包或在本机签名

预览包适用于 Apple Silicon 和 macOS 14 及更高版本。将 Release 中的 ZIP 和同名 `.sha256` 文件下载到同一目录，运行以下命令核对下载并检查解压后的签名。

```sh
shasum -a 256 -c AUTO-MAS-macos-arm64.zip.sha256
ditto -x -k AUTO-MAS-macos-arm64.zip .
codesign --verify --deep --strict --verbose=2 AUTO-MAS.app
```

将应用移至「应用程序」再打开，以后注册的登录项就指向稳定的位置。ZIP 已包含 ad-hoc 签名。希望自行签名时，使用下节的源码构建命令即可，签名步骤在自己的 Mac 上执行，无需付费开发者账号。此预览包未经 Apple 公证，首次启动可能出现 Gatekeeper 提示。[Apple 关于打开下载应用的说明](https://support.apple.com/zh-cn/102445)

## 从源码开发和打包

在 Apple Silicon Mac 上准备 uv、Node 和项目锁定的 Yarn 4，然后在仓库根目录执行以下命令。

```sh
uv sync --locked --group dev
cd frontend
yarn install --immutable
yarn dev
```

源码桌面使用仓库的 Python 环境和开发端口 `36164`。在 `frontend/` 下运行 `yarn build:mac` 可构建仓库根目录的 `dist/mac-arm64/AUTO-MAS.app`。构建需要 uv 管理的 arm64 Python 3.12 和可用的锁定依赖。该命令生成本机 ad-hoc 签名的应用。对外分发的 Developer ID 签名和 Apple 公证需要另行办理。升级本地版本时替换应用包，用户数据保存在上文的资料目录。

运行 `node e2e/macos-packaged.mjs ../dist/mac-arm64/AUTO-MAS.app` 可用空资料目录验证成品首页、队列、正常退出和主进程意外退出时的后端回收。

替换本机签名的应用后，macOS 可能再次询问是否允许读取既有钥匙串项目。请先解锁钥匙串，授权后再运行需要凭据的任务或导出配置。应用会保留原密文，明文导出在无法解密时会报错。[Apple 钥匙串访问控制说明](https://developer.apple.com/documentation/security/access-control-lists)

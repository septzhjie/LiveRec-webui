# WebUI 控制台使用说明

为精简版录制器提供的可视化 Web 控制台，与录制主程序 `main.py` 共享同一套 `config/` 配置目录。

- **后端**：FastAPI + Uvicorn（`webui/`），仅在需要 WebUI 时安装 `requirements-webui.txt`。
- **前端**：原生 HTML/CSS/JS（`webui/static/`），无构建步骤、无外部 CDN 依赖。
- **解耦设计**：`main.py` 仅导入只依赖标准库的 `webui/bridge.py`，WebUI 未启动或未安装 Web 依赖也不影响命令行录制。

## 1. 功能概览

- 监控总览：查看录制器运行状态、当前直播/录制任务与最近录像文件。
- 主播管理：新增、编辑、启停、删除、批量导入直播间，支持单主播推送开关与画质设置，自动识别抖音 / 虎牙 / 斗鱼 / B站。
- 全局设置：可视化编辑 `config/config.ini`（录制与保存、网络与代理、推送通知、Cookie 凭证、高级选项），保存前自动备份。
- 日志与 Cookie 状态：实时查看日志，手动/自动校验抖音与 B站 Cookie 有效性。
- 登录鉴权：首次访问可设置管理员密码，通过 Cookie 会话保护控制台接口。

## 2. 快速开始

### 2.1 Docker Compose（推荐）

```bash
docker compose up -d --build
```

默认暴露 `8000` 端口，并挂载 `./config`、`./downloads`、`./logs`。

### 2.2 直接构建镜像

```bash
# 默认源
docker build -t douyin-live-recorder-webui:latest .

# 国内网络（pip 走清华源）
docker build \
  --build-arg PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple \
  -t douyin-live-recorder-webui:latest .

# 运行镜像
docker run -d --name dlr \
  -p 8000:8000 \
  -v $(pwd)/config:/app/config \
  -v $(pwd)/downloads:/app/downloads \
  -v $(pwd)/logs:/app/logs \
  douyin-live-recorder-webui:latest
```

### 2.3 本地运行（不用 Docker）

```bash
pip install -r requirements.txt -r requirements-webui.txt

# 终端 1：录制器
python3 main.py

# 终端 2：WebUI
uvicorn webui.app:app --host 0.0.0.0 --port 8000
```

## 3. 目录结构

```text
webui/
├── __init__.py
├── anchors.py          # 主播列表增删改查，与 config/URL_config.ini 同步
├── app.py              # FastAPI 应用与全部 API 路由
├── auth.py             # 登录鉴权与会话管理
├── bridge.py           # 录制进程 <-> WebUI 状态桥（仅依赖标准库）
├── config_io.py        # config.ini 读写与备份
├── cookie_health.py    # 抖音/B站 Cookie 定时与手动检测
├── media.py            # 录像文件浏览与处理
├── migrate.py          # 配置兼容迁移
├── paths.py            # 路径常量与 4 平台域名映射
├── runtime.py          # 运行时状态与录像索引缓存
├── schema.py           # 设置项元数据（分组/控件/说明）
├── version.py          # WebUI 版本信息
└── static/
    ├── app.js
    ├── index.html
    └── style.css
```

## 4. 环境变量

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `WEBUI_PORT` | `8000` | WebUI 监听端口 |
| `DLR_RUNTIME_FILE` | `/tmp/dlr_runtime.json` | 录制器写入运行时状态的临时文件路径 |
| `DLR_NO_CLEAR` | `1`（容器内） | 禁用主循环清屏 |
| `DLR_NONINTERACTIVE` | `1`（容器内） | 禁用交互式提示 |

## 5. 使用要点

- **配置保存**：修改全局设置会写入 `config/config.ini`，并在 `backup_config/` 保留备份。
- **平台支持**：精简版仅识别并录制抖音、虎牙、斗鱼、B站以及 `.m3u8`/`.flv` 直链。
- **Cookie 管理**：抖音建议填写完整 Cookie；Cookie 状态页支持主动触发校验并按配置推送失效提醒。
- **录像目录**：默认保存至 `./downloads`（容器内 `/app/downloads`），按平台和主播分目录存放。

## 6. 常见问题

- **访问 `/api/health` 正常但列表为空**：确认 `config/URL_config.ini` 与 `config/webui_state.json` 权限可读，且容器挂载路径正确。
- **抖音无法解析**：确认运行环境已安装 `node`（`src/javascript/x-bogus.js` 依赖），并检查 `抖音cookie` 是否有效。
- **修改配置后未立即生效**：录制器每轮循环会重新读取 `config/config.ini`；如需立即生效可重启录制进程。

## 7. 安全提示

- 公网暴露 WebUI 前请务必启用反向代理（HTTPS）并设置强密码。
- `config/config.ini` 中包含 Cookie 与推送令牌，请勿提交到公开仓库。

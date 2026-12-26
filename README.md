# DouyinLiveRecorder-webui（精简版）

基于 [ihmily/DouyinLiveRecorder](https://github.com/ihmily/DouyinLiveRecorder) 与 WebUI 控制台精简而来的直播录制工具，专注于**视频录制 + 开播推送 + WebUI 管理**。

本精简版已移除多余平台解析、弹幕录制/转字幕功能及离线处理工具，仅保留核心录制逻辑、WebUI 与必需依赖。

## 已支持平台

- 抖音（`live.douyin.com` / `v.douyin.com` / `www.douyin.com`）
- 虎牙（`www.huya.com`）
- 斗鱼（`www.douyu.com`）
- B站（`live.bilibili.com`）
- 自定义直链（`.m3u8` / `.flv`）

## 修复与新增功能

### 问题修复

- **虎牙高画质秒断修复**：移除 `main.py` 中 `OD` / `BD` / `UHD` 分流至小程序接口 `get_huya_app_stream_url()` 的逻辑，统一走网页端 `get_huya_stream_data()` + `get_huya_stream_url()`，解决原画 / 蓝光 / 超清开录 3~5 秒即断流的问题。
- **斗鱼取流方法替换**：参考 [June6699/dart_simple_live](https://github.com/June6699/dart_simple_live) 重构 `src/spider.py` 与 `src/stream.py` 的斗鱼取流链路：
  - 使用 `swf_api/homeH5Enc` 获取签名脚本（失败时回退抓取房间页）；
  - 使用一致的设备号 `did`（优先取 Cookie 中的 `acf_did`，匿名态使用进程内随机 32 位 hex）与桌面端 UA；
  - 采用两步法 `getH5Play`：先拉取 `cdnsWithName`（`scdn*` 排到最后），再按优选 CDN 顺序请求目标画质并校验 `error == 0`；
  - 对 `rtmp_live` 做 `html.unescape()` 反转义，并对同时包含 `expire=300` 与 `fcdn=ws` 的地址追加 `&expire=0`。
  - *注：斗鱼匿名态高画质流默认携带 `expire=300`（5 分钟断流）；填入包含 `acf_auth` 的斗鱼登录 Cookie 后可获取 `expire=0` 的不断流地址。*
- **移除残留变量引用**：清理 `main.py` 精简海外平台后遗留的 `overseas_platform_host` 循环，修复 `NameError`。
- **抖音匿名探活报错修复**（PR #1）：修复匿名探活跳过完整检测时 `port_info` 为 `list` 引发的 `AttributeError`。
- **多时段定时录制恢复修复**：确保多窗口定时录制在时段切换后能够正常恢复录制。
- **MP4 转封装优化**：为 `converts_mp4()` 的重编码与直接封装两个分支均添加 `-movflags +faststart`，将 `moov` 索引置于文件头部，支持边下边播与快速拖动进度条。

### 新增功能

- **单房间定时录制**：
  - 支持在 WebUI「添加主播 / 编辑主播」中为每个房间独立配置定时录制（开关、多时段 `HH:MM` 增删、星期筛选，支持跨午夜如 `20:00-02:00`）；
  - 规则存储在 `config/webui_state.json`，录制器通过 `webui/bridge.py` 按 `mtime` 热加载，**修改无需重启**；
  - 非时段内开录前自动拦截并标记为「非时段待命」（不请求 API、不触发推送）；录制中离开时段后自动向 `ffmpeg` 发送优雅退出信号并正常执行转封装收尾。
- **WebUI Cookie 自动解析精简**：
  - 在「全局设置 → Cookie 凭证」粘贴浏览器完整 Cookie 并保存时，`webui/schema.py` 自动去除 `Cookie:` 前缀、换行、多余空格与重复键，仅保留各平台必需/核心字段，并回显精简前后数量统计：
    - 斗鱼：`acf_auth`、`acf_did`、`dy_did`、`acf_uid`
    - B站：`SESSDATA`、`bili_jct`、`DedeUserID`、`DedeUserID__ckMd5`、`buvid3`、`buvid4`、`sid`
    - 抖音：`ttwid`、`sessionid`、`sessionid_ss`、`sid_guard`、`sid_tt`、`uid_tt`、`uid_tt_ss`、`msToken`、`odin_tt`、`__ac_nonce`、`__ac_signature`、`passport_csrf_token`、`csrf_session_id`
    - 虎牙：`yyuid`、`udb_uid`、`udb_n`、`udb_oar`、`udb_passdata`、`udb_guiddata`、`udb_deviceid`、`PHPSESSID`、`guid`
  - 若输入未匹配到任何白名单字段，则保留清洗后的原文以避免误清空。

## 项目结构

```text
.
├── config/
│   ├── config.ini          # 全局录制、推送与 Cookie 配置
│   └── URL_config.ini      # 直播间监控列表
├── docker/
│   ├── entrypoint.sh       # 容器入口脚本
│   └── supervisord.conf    # 容器内进程托管（录制器 + WebUI）
├── i18n/                   # 多语言资源
├── src/
│   ├── http_clients/       # 同步/异步 HTTP 客户端
│   ├── javascript/
│   │   └── x-bogus.js      # 抖音签名脚本
│   ├── ab_sign.py          # 抖音签名算法
│   ├── initializer.py      # 环境初始化（Node.js 检测等）
│   ├── logger.py           # 日志配置
│   ├── proxy.py            # 代理检测
│   ├── room.py             # 抖音房间信息解析
│   ├── spider.py           # 4 平台直播数据抓取
│   ├── stream.py           # 4 平台流地址与画质选择
│   └── utils.py            # 通用工具函数
├── tests/                  # 单元测试
├── webui/                  # FastAPI + 原生前端控制台
│   └── static/
├── Dockerfile
├── Dockerfile.slim         # 精简版多阶段镜像构建文件（推荐）
├── docker-compose.yml
├── ffmpeg_install.py       # FFmpeg 检测与安装
├── i18n.py
├── main.py                 # 录制主程序入口
├── msg_push.py             # 推送通知（微信/钉钉/TG/邮箱/Bark/NTFY/PushPlus）
├── pyproject.toml
├── requirements.txt        # 录制器核心依赖
├── requirements-webui.txt  # WebUI 依赖
├── README.md
└── WEBUI.md                # WebUI 详细使用说明
```

## 快速开始

### 环境依赖

- Python 3.10+
- `ffmpeg`（负责录制与转封装）
- `node`（供抖音 `x-bogus.js` 签名脚本执行）

### 本地运行

```bash
pip install -r requirements.txt -r requirements-webui.txt

# 终端 1：启动录制主程序
python3 main.py

# 终端 2：启动 WebUI 控制台（默认端口 8000）
uvicorn webui.app:app --host 0.0.0.0 --port 8000
```

### Docker Hub 预构建镜像

镜像仓库：[https://hub.docker.com/r/septzhjie/liverec-webui](https://hub.docker.com/r/septzhjie/liverec-webui)

| Tag | 大小（解压后） | 平台 | 说明 |
| --- | :---: | :---: | --- |
| `2026.12.27.1-slim` | ~766 MB | `linux/amd64` | **推荐**。基于最新 `main`（`78eaf74`，含 PR #1 修复与 `Dockerfile.slim`） |
| `2026.12.26.1-slim` | ~766 MB | `linux/amd64` | 精简版（基于 `6786ba6`） |
| `2026.12.26.1` | ~1.17 GB | `linux/amd64` | 标准版（基于 `Dockerfile` + apt 全量依赖） |

```bash
docker pull septzhjie/liverec-webui:2026.12.27.1-slim
```

### Docker Compose 运行（推荐）

`docker-compose.yml` 默认使用精简版 `Dockerfile.slim`：

```bash
docker compose up -d
# 或本地重新构建后启动
docker compose up -d --build
```

启动后访问 `http://<宿主机IP>:8000`。详细说明请查看 [WEBUI.md](./WEBUI.md)。

### 常用命令

```bash
# 查看日志
docker compose logs -f

# 查看容器内进程状态（录制器 + WebUI）
docker exec douyin-live-recorder supervisorctl -c /app/docker/supervisord.conf status

# 重启服务
docker compose restart

# 停止并移除容器
docker compose down
```

### 本地构建镜像

```bash
# 精简版（推荐，约 766 MB：静态 ffmpeg/ffprobe + 单文件 node + pip 安装 supervisor）
docker build -f Dockerfile.slim --platform linux/amd64 \
  --build-arg BUILD_TIME="$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
  --build-arg GIT_SHA="$(git rev-parse --short HEAD)" \
  -t septzhjie/liverec-webui:2026.12.27.1-slim .

# 标准版（基于原 Dockerfile）
docker build -t septzhjie/liverec-webui:2026.12.26.1 .

# 国内网络可指定 pip 镜像源
docker build -f Dockerfile.slim \
  --build-arg PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple \
  -t septzhjie/liverec-webui:2026.12.27.1-slim .
```

## 核心配置说明

### `config/URL_config.ini`

每行一个直播间地址，支持可选画质和主播备注，行首加 `#` 可暂停监控：

```ini
原画,https://live.douyin.com/123456,主播: 示例主播
https://live.bilibili.com/789012
#https://www.huya.com/xxxxxx
```

### `config/config.ini`

- **`[录制设置]`**：保存路径、目录/文件名规则、保存格式（推荐 `ts`，录制结束后可自动转封装 `mp4`）、分段录制、卡死超时重连、B站开播快速检测、抖音匿名探活、代理设置等。
- **`[推送配置]`**：支持微信（息知）、钉钉、Telegram、SMTP 邮件、Bark、NTFY、PushPlus，以及 Cookie 失效提醒。
- **`[Cookie]`**：仅保留 `抖音cookie`、`虎牙cookie`、`斗鱼cookie`、`b站cookie`。

### Cookie 失效提醒

在 `[推送配置]` 中开启 `cookie失效推送(是/否) = 是` 后，程序会按设定间隔检查抖音（Cookie 过期时间）与 B站（登录态接口）凭证，失效或 7 天内即将过期时通过已配置的推送渠道提醒。

## 相关与致谢

- 上游项目：[ihmily/DouyinLiveRecorder](https://github.com/ihmily/DouyinLiveRecorder)
- 斗鱼取流实现参考：[June6699/dart_simple_live](https://github.com/June6699/dart_simple_live)
- 许可证：MIT（见 [LICENSE](./LICENSE)）

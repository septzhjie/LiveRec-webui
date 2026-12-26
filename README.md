# DouyinLiveRecorder-webui（精简版）

基于 [ihmily/DouyinLiveRecorder](https://github.com/ihmily/DouyinLiveRecorder) 与 WebUI 控制台精简而来的直播录制工具，专注于**视频录制 + 开播推送 + WebUI 管理**。

本精简版已移除多余平台解析、弹幕录制/转字幕功能及离线处理工具，仅保留核心录制逻辑、WebUI 与必需依赖。

## 已支持平台

- 抖音（`live.douyin.com` / `v.douyin.com` / `www.douyin.com`）
- 虎牙（`www.huya.com`）
- 斗鱼（`www.douyu.com`）
- B站（`live.bilibili.com`）
- 自定义直链（`.m3u8` / `.flv`）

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

### Docker Compose 运行（推荐）

```bash
docker compose up -d --build
```

启动后访问 `http://<宿主机IP>:8000`。详细说明请查看 [WEBUI.md](./WEBUI.md)。

### 常用命令

```bash
# 查看日志
docker compose logs -f

# 重启服务
docker compose restart

# 停止并移除容器
docker compose down
```

### 本地构建镜像

```bash
docker build -t douyin-live-recorder-webui:latest .

# 国内网络可指定 pip 镜像源
docker build \
  --build-arg PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple \
  -t douyin-live-recorder-webui:latest .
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
- 许可证：MIT（见 [LICENSE](./LICENSE)）

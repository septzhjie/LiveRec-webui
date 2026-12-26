# -*- encoding: utf-8 -*-
"""录制进程 <-> WebUI 的桥。

这个模块被 main.py 直接导入，因此**只允许依赖标准库**，
不能拖入 FastAPI 等 Web 依赖，否则会拖慢/影响录制主进程启动。
"""
import json
import os
import re
import threading
import time
from datetime import datetime, timedelta

_RUNTIME_FILE = os.environ.get('DLR_RUNTIME_FILE', '/tmp/dlr_runtime.json')
_STATE_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                           'config', 'webui_state.json')

_START_TS = time.time()

_LOCK = threading.Lock()
_THREADS = {}
_STATE_CACHE = {'mtime': 0.0, 'map': None}


def _norm(url: str) -> str:
    if not url:
        return ''
    u = re.sub(r'^[a-zA-Z]+://', '', url.strip())
    u = u.split('?')[0].split('#')[0].rstrip('/')
    u = re.sub(r'^www\.', '', u, flags=re.I)
    return u.lower()


def _anchor_map() -> dict:
    """{归一化网址: {'notify':..., 'schedule':...}}，按文件 mtime 缓存。"""
    try:
        mtime = os.path.getmtime(_STATE_FILE)
    except OSError:
        return {}
    if _STATE_CACHE['map'] is not None and _STATE_CACHE['mtime'] == mtime:
        return _STATE_CACHE['map']
    result = {}
    try:
        with open(_STATE_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
        for a in data.get('anchors', []):
            result[_norm(a.get('url', ''))] = {
                'notify': bool(a.get('notify', True)),
                'schedule': a.get('schedule'),
            }
    except (OSError, ValueError):
        result = {}
    _STATE_CACHE.update(mtime=mtime, map=result)
    return result


_TIME_RE = re.compile(r'^(\d{1,2}):(\d{2})$')


def _parse_hhmm(value: str) -> int | None:
    if not isinstance(value, str):
        return None
    m = _TIME_RE.match(value.strip())
    if not m:
        return None
    hh, mm = int(m.group(1)), int(m.group(2))
    if not (0 <= hh <= 23 and 0 <= mm <= 59):
        return None
    return hh * 60 + mm


def schedule_matches(schedule: dict | None, now: datetime | None = None) -> bool:
    """判断给定时间是否落在定时录制规则内。未启用或无规则时返回 True（全天录制）。"""
    if not isinstance(schedule, dict) or not schedule.get('enabled'):
        return True
    windows = schedule.get('windows') or []
    if not windows:
        return True
    now = now or datetime.now()
    cur_min = now.hour * 60 + now.minute
    raw_days = schedule.get('weekdays')
    if isinstance(raw_days, list) and raw_days:
        days = {int(d) for d in raw_days if str(d).isdigit() and 1 <= int(d) <= 7}
        if not days:
            days = {1, 2, 3, 4, 5, 6, 7}
    else:
        days = {1, 2, 3, 4, 5, 6, 7}
    today = now.isoweekday()
    yesterday = (now - timedelta(days=1)).isoweekday()

    for win in windows:
        if not isinstance(win, dict):
            continue
        start = _parse_hhmm(str(win.get('start', '')))
        end = _parse_hhmm(str(win.get('end', '')))
        if start is None or end is None:
            continue
        if start == end:
            if today in days:
                return True
        elif start < end:
            if today in days and start <= cur_min < end:
                return True
        else:
            # 跨午夜：start~24:00 看当天星期，00:00~end 看昨天星期
            if (today in days and cur_min >= start) or (yesterday in days and cur_min < end):
                return True
    return False


def get_schedule(url: str) -> dict | None:
    m = _anchor_map()
    if not m:
        return None
    sched = (m.get(_norm(url)) or {}).get('schedule')
    return sched if isinstance(sched, dict) else None


def is_schedule_active(url: str, now: datetime | None = None) -> bool:
    """单个主播当前是否处于允许录制的定时时段内。"""
    return schedule_matches(get_schedule(url), now=now)


def format_schedule_text(schedule: dict | None) -> str:
    """将定时规则格式化为简短可读文本，供 WebUI 徽章与日志使用。"""
    if not isinstance(schedule, dict) or not schedule.get('enabled'):
        return ''
    parts = []
    for win in (schedule.get('windows') or []):
        if isinstance(win, dict) and win.get('start') and win.get('end'):
            parts.append(f"{win['start']}-{win['end']}")
    return ', '.join(parts)


def is_notify_enabled(url: str) -> bool:
    """单个主播是否允许推送。列表里没登记的一律放行。"""
    m = _anchor_map()
    if not m:
        return True
    return bool((m.get(_norm(url)) or {}).get('notify', True))


def is_anchor_known(url: str) -> bool:
    m = _anchor_map()
    return (not m) or (_norm(url) in m)


def mark(url: str, **kwargs) -> None:
    """记录某个监测线程的实时状态。"""
    if not url:
        return
    with _LOCK:
        item = _THREADS.get(url)
        if item is None:
            item = {'url': url, 'status': 'waiting', 'name': '', 'started': time.time()}
            _THREADS[url] = item
        item.update(kwargs)
        item['updated'] = time.time()


def unmark(url: str) -> None:
    with _LOCK:
        _THREADS.pop(url, None)


def flush(running=None, monitoring: int = 0, error_count: int = 0,
          version: str = '', recording=None) -> None:
    """由 display_info 周期调用，把状态落到 json 供 WebUI 读取。"""
    with _LOCK:
        threads = sorted(_THREADS.values(), key=lambda t: t.get('started', 0))
    payload = {
        'beat': time.time(),
        'started_at': _START_TS,
        'pid': os.getpid(),
        'version': version,
        'monitoring': monitoring,
        'error_count': error_count,
        'running': list(running or []),
        'recording': sorted(recording or []),
        'threads': threads,
        'updated_at': time.strftime('%Y-%m-%d %H:%M:%S'),
    }
    try:
        tmp = f'{_RUNTIME_FILE}.{os.getpid()}.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(payload, f, ensure_ascii=False)
        os.replace(tmp, _RUNTIME_FILE)
    except OSError:
        pass

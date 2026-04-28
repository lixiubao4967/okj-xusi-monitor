# NOA 预约监控脚本

自动监控指定预约页面是否出现空位，有空位时立即发送通知，支持自动抢占预约。

---

## 获取代码

```bash
git clone https://github.com/lixiubao4967/okj-xusi-monitor.git
cd okj-xusi-monitor
```

---

## 环境要求

- macOS（通知功能依赖系统弹窗）
- Python 3.10+
- 网络可访问目标预约网站

---

## 安装依赖

```bash
pip3 install playwright requests --break-system-packages
playwright install chromium
```

---

## 配置

打开 `config.py`，填写以下内容：

### 1. 登录账号

```python
NOA_EMAIL = "你的邮箱@example.com"
NOA_PASSWORD = "你的密码"
```

### 2. 目标预约页面

```python
CLASS_URL = "https://www.noadance.com/reserve/?tn=G&g=99&l=01&i=1472&b=2&tf=1800&tt=1915&wd=3"
```

> 把这个 URL 替换为你实际要监控的预约页面地址。

### 3. 检查频率

```python
CHECK_INTERVAL = 300   # 单位：秒。300 = 每 5 分钟检查一次
```

建议值：
- `60` — 每 1 分钟（适合临近考试日、空位很快被抢的情况）
- `300` — 每 5 分钟（日常监控，推荐）

### 4. 通知方式

脚本支持三种通知方式，可以同时开启多个：

#### macOS 桌面弹窗（默认开启）

```python
NOTIFY_MACOS = True
```

无需任何额外配置，有空位时桌面右上角会弹出通知。

#### LINE 通知（推荐，手机也能收到）

1. 打开 https://notify-bot.line.me/my/，点击「Generate token」生成令牌
2. 在 `config.py` 中填入：

```python
NOTIFY_LINE = True
LINE_TOKEN = "粘贴你的令牌"
```

#### 邮件通知

```python
NOTIFY_EMAIL = True
SMTP_USER = "你的Gmail地址@gmail.com"
SMTP_PASS = "Gmail 应用专用密码"   # 在 Google 账号 → 安全 → 应用密码 中生成
NOTIFY_TO_EMAIL = "接收通知的邮箱"
```

---

## 运行

### 仅监控，有空位时通知我

```bash
python3 monitor.py
```

### 监控 + 自动抢位

发现空位后，脚本会自动完成以下操作，无需人工干预：

1. 选中最近可用的日期
2. 点击「確認する」打开确认弹窗
3. 点击「予約する」提交预约
4. 确认跳转到完成页面后，发送"预约成功"通知并退出

```bash
python3 monitor.py --auto-book
```

> **注意**：自动抢位会直接提交预约，无法撤销。运行前请确认账号状态正常（已登录、课程余额充足、无时间冲突）。

按 `Ctrl+C` 停止监控。

---

## 运行示例输出

**仅监控模式：**

```
NOA Dance Monitor starting — checking every 300s
Target: https://www.noadance.com/reserve/...
Auto-book: False

[14:30:01] Logging in...
[14:30:04] Login successful.
[14:30:05] Check #1 — looking for available slots...
[14:30:08] No available slots.
[14:35:08] Check #2 — looking for available slots...
[14:35:11] NOTIFY: NOA Dance — 空き発見! — Available: 5/7(水), 5/14(水)
```

**自动抢位模式：**

```
NOA Dance Monitor starting — checking every 300s
Target: https://www.noadance.com/reserve/...
Auto-book: True

[14:30:01] Logging in...
[14:30:04] Login successful.
[14:30:05] Check #1 — looking for available slots...
[14:30:11] NOTIFY: NOA Dance — 空き発見! — Available: 5/7(水)
[14:30:11] Booking slot: 5/7(水) (SEQ=20480)
[14:30:18] Booking confirmed: 5/7(水)
[14:30:18] NOTIFY: NOA Dance — 予約完了! — Booked: 5/7(水)
```

---

## 常见问题

**Q：登录失败怎么办？**
先在浏览器手动登录一次，确认账号密码正确，再重新运行脚本。

**Q：运行约 4 小时后停了？**
脚本会每 50 次检查自动重新登录。如果登录失败（比如密码被修改），它会发送错误通知并退出。

**Q：如何后台持续运行？**

```bash
nohup python3 monitor.py > monitor.log 2>&1 &
```

查看日志：

```bash
tail -f monitor.log
```

停止后台进程：

```bash
pkill -f monitor.py
```

---

## 文件说明

| 文件 | 说明 |
|------|------|
| `monitor.py` | 主程序 |
| `config.py` | 配置文件（账号、URL、通知方式） |
| `requirements.txt` | Python 依赖列表 |

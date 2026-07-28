# Financial Daily 安装与使用指南

## 快速开始

### 1. 复制项目到工作目录
当前项目位于临时可视化目录，建议复制到 `C:\codex\Financial Daily\`。

如果遇到权限问题，以管理员身份运行 PowerShell 执行：
```powershell
takeown /F "C:\codex\Financial Daily" /R /D Y
icacls "C:\codex\Financial Daily" /grant "$env:USERNAME:(OI)(CI)F" /T
```
然后手动复制所有文件过去。

### 2. 运行日报
```batch
cd C:\codex\Financial Daily
run.bat
```

或直接：
```powershell
python main.py
```

### 3. 命令行参数
```
--config CONFIG    配置文件路径 (默认: config.yaml)
--date YYYY-MM-DD  指定日期 (默认今天)
--output DIR       输出目录 (默认: ./reports)
--no-stocks        跳过美股分析
--no-crypto        跳过加密货币分析
--push             推送到微信
--text-only        仅生成文本版
```

示例：
```batch
# 完整运行 + 微信推送
python main.py --push

# 仅分析加密货币 (跳过美股，速度更快)
python main.py --no-stocks

# 指定日期 (回测历史)
python main.py --date 2026-07-20
```

### 4. 微信推送配置

编辑 `config.yaml`:
```yaml
wechat:
  enabled: true
  sct_key: "SCT123456xxxx"        # Server酱 SendKey (免费注册: https://sct.ftqq.com/)
  pushplus_token: "abc123xxxx"    # PushPlus Token (免费注册: https://www.pushplus.plus/)
```

二选一即可。注册后在对应平台获取 Key/Token 填入配置。

### 5. 设置每日自动运行

以管理员身份运行 PowerShell：
```powershell
cd C:\codex\Financial Daily
python scheduler.py --install --hour 8 --minute 30
```

这会创建 Windows 计划任务，每天早上 8:30 自动生成日报。

其他调度命令：
```powershell
python scheduler.py --check     # 检查任务状态
python scheduler.py --remove    # 移除任务
```

## 项目结构

```
financial_daily/
  config.yaml          # 配置文件 (币种列表、指标参数、微信Token等)
  main.py              # 主入口
  run.bat              # Windows 快速运行脚本
  
  fetcher/
    crypto.py          # CoinGecko API 加密货币数据抓取
    stocks.py          # Yahoo Finance 美股数据抓取
    news.py            # CryptoPanic + RSS 新闻聚合
  
  analysis/
    indicators.py      # RSI/EMA 技术指标计算 + 影线检测
    screener.py        # 综合筛选评分排名引擎
  
  report/
    generator.py       # HTML日报生成 + 文本摘要
  
  push_wechat.py       # Server酱/PushPlus 微信推送
  
  scheduler.py         # Windows计划任务管理
  test_quick.py        # 快速功能测试 (使用模拟数据)
  
  reports/             # 输出目录
    daily_report_YYYYMMDD.html
    daily_report_YYYYMMDD.txt
```

## 筛选逻辑说明

### 评分维度
| 信号 | 加分 |
|------|------|
| RSI超卖 (1h/4h/1d 任一 <30) | +3 |
| RSI超买 (1h/4h/1d 任一 >70) | +2 |
| EMA多头排列 4H | +2 |
| EMA多头排列 1D | +3 |
| EMA空头排列 4H | +2 |
| EMA空头排列 1D | +3 |
| RSI+EMA方向共振 | +2 |
| 多时间框架RSI一致 | +1 |
| 频繁上下插针 | -5 (一票否决) |

### 排除条件
- 15%以上K线存在异常插针 (影线占比>60%)
- 综合评分 < 1 分
- 数据不足无法计算指标

## 数据源
- **加密货币**: CoinGecko API v3 (免费, 无需API Key)
- **美股**: Yahoo Finance (免费CSV下载)
- **新闻**: CryptoPanic + Yahoo Finance RSS

## 依赖
- Python 3.10+
- pandas, numpy (已内置)
- PyYAML (已内置)

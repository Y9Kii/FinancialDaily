"""Configuration loader."""
try:
    import yaml
except ImportError:
    yaml = None
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Config:
    coin_list: list[str] = field(default_factory=lambda: ["BTC", "ETH", "SOL"])
    stock_token_list: list[str] = field(default_factory=list)
    stock_list: list[str] = field(default_factory=lambda: ["AAPL", "NVDA"])
    timeframes: list[str] = field(default_factory=lambda: ["1h", "4h", "1d"])
    rsi_period: int = 14
    rsi_overbought: float = 70.0
    rsi_oversold: float = 30.0
    ema_periods: list[int] = field(default_factory=lambda: [21, 55, 100, 200])
    atr_period: int = 14
    atr_min_pct: float = 0.5
    atr_max_pct: float = 8.0
    wick_threshold: float = 0.6
    wick_max_ratio: float = 0.15
    volume_ratio_threshold: float = 1.2
    divergence_lookback_4h: int = 20
    divergence_lookback_1d: int = 50
    output_dir: str = "./reports"
    cn: dict = field(default_factory=dict)


def load_config(path: str = "config.yaml") -> Config:
    """Load configuration from YAML file."""
    if yaml is None:
        raise RuntimeError(
            "缺少 PyYAML，无法解析配置文件。请先执行: python -m pip install -r requirements.txt"
        )
    config_path = Path(path)
    if not config_path.exists():
        config_path = Path(__file__).parent.parent / path
    if not config_path.exists():
        return Config()

    with open(config_path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}

    raw.pop("wechat", None)  # 旧版微信推送配置，已废弃
    return Config(**raw)

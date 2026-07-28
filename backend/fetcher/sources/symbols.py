"""Symbol mapping: internal name -> exchange-specific identifiers."""

# CoinGecko ID mapping (common crypto)
COINGECKO_IDS = {
    "BTC": "bitcoin", "ETH": "ethereum", "BNB": "binancecoin",
    "SOL": "solana", "XRP": "ripple", "ADA": "cardano",
    "DOGE": "dogecoin", "AVAX": "avalanche-2", "DOT": "polkadot",
    "LINK": "chainlink", "LTC": "litecoin", "ATOM": "cosmos",
    "NEAR": "near", "OP": "optimism", "ARB": "arbitrum",
    "APT": "aptos", "SUI": "sui", "MATIC": "matic-network",
    "SHIB": "shiba-inu", "UNI": "uniswap", "AAVE": "aave",
    "TRX": "tron", "TON": "the-open-network", "INJ": "injective-protocol",
    "FIL": "filecoin", "XLM": "stellar", "PEPE": "pepe",
    "WLD": "worldcoin-wld", "ONDO": "ondo-finance",
}

# CoinMarketCap symbol mapping (same as internal for most)
CMC_SYMBOLS = {
    "BTC": "BTC", "ETH": "ETH", "BNB": "BNB", "SOL": "SOL",
    "XRP": "XRP", "ADA": "ADA", "DOGE": "DOGE", "AVAX": "AVAX",
    "DOT": "DOT", "LINK": "LINK", "LTC": "LTC", "ATOM": "ATOM",
    "NEAR": "NEAR", "SUI": "SUI", "SHIB": "SHIB", "UNI": "UNI",
    "AAVE": "AAVE", "TRX": "TRX", "TON": "TON",
}

# OKX: append -USDT to internal name for spot pairs
def to_okx_instid(symbol: str) -> str:
    return f"{symbol.upper()}-USDT"

def okx_to_internal(inst_id: str) -> str:
    return inst_id.replace("-USDT", "")

# CoinGecko: look up ID, return None if unknown
def to_coingecko_id(symbol: str) -> str | None:
    return COINGECKO_IDS.get(symbol.upper())

# CMC: look up symbol
def to_cmc_symbol(symbol: str) -> str | None:
    return CMC_SYMBOLS.get(symbol.upper())

# Default symbol pool when Binance discovery is unavailable
DEFAULT_CRYPTO_SYMBOLS = [
    "BTC", "ETH", "BNB", "SOL", "XRP", "ADA", "DOGE", "AVAX",
    "DOT", "LINK", "LTC", "ATOM", "NEAR", "OP", "ARB", "APT",
    "SUI", "MATIC", "SHIB", "UNI", "AAVE", "TRX", "TON", "INJ",
    "FIL", "XLM", "PEPE", "WLD", "ONDO",
]

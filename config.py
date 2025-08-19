"""
Ronin Bot Configuration
Single source of truth for all parameters and settings.
No secrets in code - all tunables externalized here.
"""

CONFIG = {
    # Time & sessions (authoritative checks in UTC)
    "timezone": "America/New_York",          # for human-friendly session windows
    "sessions": [["09:30", "12:30"], ["14:30", "16:00"]],
    
    # Data
    "timeframe": "15m",
    "z_lookback": 20,
    "atr_period": 20,
    
    # Signal thresholds
    "z_thresh": 1.9,
    "atr_mult": 1.5,
    "rr": 2.0,                               # TP = rr * risk distance
    
    # Trading policy
    "one_position_at_a_time": True,
    "confirm_next_bar": True,
    "allow_longs": True,
    "allow_shorts": True,
    
    # Sizing & spread
    "spread": 0.0,                           # 0 if using mid; can override per instrument
    "risk_base_pct": 0.01,                   # 1% base
    "risk_red_pct": 0.005,                   # 0.5% when day PnL < 0
    "risk_up_pct": 0.015,                    # 1.5% after +$500 equity
    
    # FTMO-style guards (USD example)
    "max_daily_loss": 500.0,
    "max_total_loss": 1000.0,
    "profit_target": 1000.0,
    "min_active_days": 4
}

def get_config():
    """Return a copy of the configuration dictionary"""
    return CONFIG.copy()

def validate_config(cfg=None):
    """Validate configuration parameters"""
    if cfg is None:
        cfg = CONFIG
    
    # Basic validation
    assert cfg["z_thresh"] > 0, "z_thresh must be positive"
    assert cfg["atr_mult"] > 0, "atr_mult must be positive"
    assert cfg["rr"] > 0, "risk-reward ratio must be positive"
    assert 0 < cfg["risk_base_pct"] < 1, "risk_base_pct must be between 0 and 1"
    assert 0 < cfg["risk_red_pct"] < 1, "risk_red_pct must be between 0 and 1"
    assert 0 < cfg["risk_up_pct"] < 1, "risk_up_pct must be between 0 and 1"
    assert cfg["max_daily_loss"] > 0, "max_daily_loss must be positive"
    assert cfg["max_total_loss"] > 0, "max_total_loss must be positive"
    assert cfg["profit_target"] > 0, "profit_target must be positive"
    assert cfg["min_active_days"] >= 0, "min_active_days must be non-negative"
    
    return True

if __name__ == "__main__":
    # Test config loading
    config = get_config()
    validate_config(config)
    print("✅ Configuration loaded and validated successfully")
    print(f"Timezone: {config['timezone']}")
    print(f"Sessions: {config['sessions']}")
    print(f"Risk base: {config['risk_base_pct']:.1%}")

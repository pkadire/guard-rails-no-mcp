"""
trade_service.py
================
Mock trade database.
Replace with your real DB/API call when ready.
"""

MOCK_TRADES = {
    "TRD-4821": {"id": "TRD-4821", "status": "Settled",    "asset": "AAPL", "qty": 150, "price": "$182.40", "date": "2026-04-11", "counterparty": "Goldman Sachs"},
    "TRD-1234": {"id": "TRD-1234", "status": "Settled",    "asset": "TSLA", "qty":  50, "price": "$234.10", "date": "2026-04-10", "counterparty": "JP Morgan"},
    "TRD-9999": {"id": "TRD-9999", "status": "Failed",     "asset": "AMZN", "qty":  30, "price": "$185.60", "date": "2026-04-12", "counterparty": "Citi"},
    "99201":    {"id": "99201",    "status": "Pending",     "asset": "MSFT", "qty": 200, "price": "$415.00", "date": "2026-04-13", "counterparty": "Morgan Stanley"},
    "TRD-5500": {"id": "TRD-5500", "status": "Processing", "asset": "NVDA", "qty":  80, "price": "$875.20", "date": "2026-04-13", "counterparty": "UBS"},
}


def get_trade(trade_id: str) -> dict:
    """
    Look up a trade by ID.
    Returns the trade dict if found, or None.
    """
    tid = trade_id.strip().upper()
    return MOCK_TRADES.get(tid) or MOCK_TRADES.get(trade_id.strip())

# utils_postcode.py
# Lightweight postcode to state helper, offline.
# Ranges are inclusive. Add more as needed.

RANGES = [
    ("ACT", [(200, 299), (2600, 2618), (2900, 2920)]),
    ("NSW", [(1000, 2599), (2619, 2899), (2921, 2999)]),
    ("VIC", [(3000, 3999), (8000, 8999)]),
    ("QLD", [(4000, 4999), (9000, 9999)]),
    ("SA",  [(5000, 5799), (5800, 5999)]),
    ("WA",  [(6000, 6797), (6800, 6999)]),
    ("TAS", [(7000, 7999)]),
    ("NT",  [(800,  899),  (900,  999)]),
]

def state_from_postcode(pc: str) -> str:
    try:
        n = int(pc)
    except Exception:
        return ""
    for state, spans in RANGES:
        for lo, hi in spans:
            if lo <= n <= hi:
                return state
    return ""

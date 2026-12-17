"""Tiny helpers shared by several modules."""


def fmt_dur(seconds):
    """90 -> '1m', 3700 -> '1h 01m', 20 -> '20s'."""
    s = int(round(seconds))
    if s < 60:
        return f"{s}s"
    m = s // 60
    if m < 60:
        return f"{m}m"
    h, m = divmod(m, 60)
    return f"{h}h {m:02d}m"

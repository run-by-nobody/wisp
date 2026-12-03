"""time: now, clock, duration, date (docs/STDLIB.md, section time)."""
import datetime
import math
import time

from wisp.stdlib.registry import builtin
from wisp.stdlib._check import want_num
from wisp.values import Panic, fmt


@builtin("now", 0)
def now():
    """Wall-clock time: seconds since 1970-01-01 00:00:00 UTC, as a float."""
    return time.time()


@builtin("clock", 0)
def clock():
    """A clock that never goes back: only the difference of two readings means anything."""
    return time.perf_counter()


def _finite(fname, x):
    want_num(fname, x)
    if isinstance(x, float) and (math.isnan(x) or math.isinf(x)):
        raise Panic("%s: not a finite number: %s" % (fname, fmt(x)))
    return x


@builtin("duration", 1)
def duration(seconds):
    """A length of time as short text: 840us, 12.5ms, 3.20s, 2m 05s, 1h 02m 05s."""
    s = _finite("duration", seconds)
    if s < 0:
        raise Panic("duration: negative duration: " + fmt(s))
    if s < 0.001:
        return "%dus" % round(s * 1e6)
    if s < 1:
        return "%.1fms" % (s * 1e3)
    if s < 60:
        return "%.2fs" % s
    whole = int(s)
    h, rest = divmod(whole, 3600)
    m, sec = divmod(rest, 60)
    if h == 0:
        return "%dm %02ds" % (m, sec)
    return "%dh %02dm %02ds" % (h, m, sec)


@builtin("date", 1)
def date(t):
    """A moment (seconds since 1970, UTC) as ISO 8601 text to the second: 2026-11-25T09:30:00Z."""
    t = _finite("date", t)
    try:
        d = datetime.datetime(1970, 1, 1) + datetime.timedelta(seconds=math.floor(t))
    except OverflowError:
        raise Panic("date: out of range (years 1 to 9999): " + fmt(t))
    return d.strftime("%Y-%m-%dT%H:%M:%SZ") if d.year >= 1000 else "%04d" % d.year + d.strftime("-%m-%dT%H:%M:%SZ")

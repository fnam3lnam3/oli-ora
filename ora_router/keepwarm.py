"""Keep an agent's cached prompt prefix warm between wakes.

A prompt cache entry expires five minutes or one hour after it was last used. The
next request then pays to write the whole prefix again, at 1.25 or 2 times the input
price, where a read costs a small fraction of it. During the hours configured here,
the gateway re-reads each active prefix shortly before it would expire, with a request
that generates nothing (``max_tokens: 0``).

The last request per key and model is held in memory only, never written to disk.
"""

from __future__ import annotations

import datetime as dt
import logging
import threading
import time
from dataclasses import dataclass, field
from zoneinfo import ZoneInfo

from ora_router.config import Key, Provider, Target, glob_any
from ora_router.pricing import cost_usd

log = logging.getLogger("ora_router")
DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
TTL_SECONDS = {"5m": 300.0, "1h": 3600.0}
REFRESH_AT = 0.85  # fraction of the TTL after which the prefix is re-read


@dataclass
class KeepWarmConfig:
    enabled: bool = False
    keys: list[str] = field(default_factory=lambda: ["*"])
    timezone: str = "UTC"
    hours: str = "08:00-19:00"
    days: list[str] = field(default_factory=lambda: list(DAYS[:5]))
    max_idle_minutes: int = 180  # stop refreshing a prefix no real request has used for this long

    def __post_init__(self):
        try:
            start, end = self.hours.split("-")
            self._start, self._end = dt.time.fromisoformat(start), dt.time.fromisoformat(end)
            self._tz = ZoneInfo(self.timezone)
        except Exception as e:  # noqa: BLE001
            raise ValueError(f"keepwarm: bad hours or timezone ({e})") from None
        self.days = [d.lower()[:3] for d in self.days]
        if set(self.days) - set(DAYS):
            raise ValueError(f"keepwarm: days must be among {DAYS}")

    def active(self, now: float) -> bool:
        local = dt.datetime.fromtimestamp(now, self._tz)
        if DAYS[local.weekday()] not in self.days:
            return False
        t = local.time()
        if self._start <= self._end:
            return self._start <= t < self._end
        return t >= self._start or t < self._end  # a window that crosses midnight


@dataclass
class _Entry:
    key: Key
    target: Target
    params: dict
    betas: list[str]
    ttl: float
    last_real: float
    last_touch: float
    stopped: bool = False


def ping_params(params: dict) -> tuple[dict, float] | None:
    """The zero-output request that re-reads a prefix, and that prefix's TTL in seconds.

    When the system prompt carries an explicit breakpoint, only tools and the system
    prompt up to that breakpoint are sent: that is the part shared by every later wake.
    Otherwise the whole request is replayed against its automatic breakpoint.
    """
    if "format" in (params.get("output_config") or {}):
        return None  # structured outputs reject max_tokens: 0
    out = {k: v for k, v in params.items() if k not in ("fallbacks", "stream", "tool_choice")}
    out["max_tokens"] = 0
    system = params.get("system") or []
    marked = [i for i, b in enumerate(system) if isinstance(b, dict) and b.get("cache_control")]
    if marked:
        block = system[marked[-1]]
        out["system"] = system[: marked[-1] + 1]
        out["messages"] = [{"role": "user", "content": "."}]
        out.pop("cache_control", None)
        ttl = block["cache_control"].get("ttl", "5m")
    else:
        ttl = (params.get("cache_control") or {}).get("ttl", "5m")
    return out, TTL_SECONDS.get(ttl, 300.0)


class KeepWarm:
    def __init__(self, cfg: KeepWarmConfig, ledger, send):
        """``send(provider, params, betas)`` performs one non-streaming Messages call."""
        self.cfg = cfg
        self.ledger = ledger
        self.send = send
        self._entries: dict[tuple[str, str], _Entry] = {}
        self._lock = threading.Lock()
        self._stop = threading.Event()

    def note(self, key: Key, target: Target, params: dict, betas: list[str]) -> None:
        """Remember a real request that just went upstream."""
        if not self.cfg.enabled or not glob_any(self.cfg.keys, key.name):
            return
        built = ping_params(params)
        if built is None:
            return
        ping, ttl = built
        now = time.time()
        with self._lock:
            self._entries[(key.name, target.upstream)] = _Entry(
                key, target, ping, [b for b in betas if not b.startswith("server-side-fallback")],
                ttl, last_real=now, last_touch=now)

    def due(self, now: float) -> list[_Entry]:
        if not self.cfg.enabled or not self.cfg.active(now):
            return []
        with self._lock:
            for ident, e in list(self._entries.items()):
                if now - e.last_real > self.cfg.max_idle_minutes * 60:
                    del self._entries[ident]
            return [e for e in self._entries.values()
                    if not e.stopped and now - e.last_touch >= e.ttl * REFRESH_AT]

    def tick(self, now: float | None = None) -> int:
        """Refresh every prefix that is due. Returns the number of refreshes sent."""
        now = time.time() if now is None else now
        sent = 0
        for e in self.due(now):
            if now - e.last_touch >= e.ttl:
                e.stopped = True  # already expired: a ping would pay for a write nobody asked for
                continue
            if self._over_budget(e.key):
                continue
            e.last_touch = now
            started = time.time()
            try:
                usage = self.send(e.target.provider, e.params, e.betas)
            except Exception as exc:  # noqa: BLE001 - a failed refresh must never take the gateway down
                e.stopped = True
                log.warning("keepwarm for %s/%s stopped: %s", e.key.name, e.target.upstream, str(exc)[:200])
                continue
            sent += 1
            read = int(usage.get("cache_read_input_tokens") or 0)
            write = int(usage.get("cache_creation_input_tokens") or 0)
            uncached = int(usage.get("input_tokens") or 0)
            cost = cost_usd(e.target.price, uncached_input=uncached, cache_read=read,
                            cache_write_5m=0 if e.ttl > 300 else write,
                            cache_write_1h=write if e.ttl > 300 else 0, output=0)
            self.ledger.record(
                key=e.key.name, tenant=e.key.tenant, route="keepwarm", task="keepwarm",
                requested_model=e.target.slug, model=e.target.slug, provider=e.target.provider.name,
                status=200, input_tokens=uncached + read + write, output_tokens=0, cache_read=read,
                cache_write=write, cost_usd=cost, latency_ms=int((time.time() - started) * 1000),
                cache_ttl="1h" if e.ttl > 300 else "5m", gap_s=None)
            if read == 0:
                e.stopped = True  # nothing was cached to keep warm; wait for the next real request
                log.info("keepwarm for %s/%s found no cache entry; paused", e.key.name, e.target.upstream)
        return sent

    def _over_budget(self, key: Key) -> bool:
        for limit, seconds in ((key.budget_usd_per_hour, 3600), (key.budget_usd_per_day, 86400)):
            if limit is not None and self.ledger.spend(key.name, seconds) >= limit:
                return True
        return False

    def start(self, interval: float = 20.0) -> None:
        if not self.cfg.enabled:
            return

        def loop():
            while not self._stop.wait(interval):
                try:
                    self.tick()
                except Exception:  # noqa: BLE001
                    log.exception("keepwarm tick failed")

        threading.Thread(target=loop, name="ora-keepwarm", daemon=True).start()

    def stop(self) -> None:
        self._stop.set()


def send_ping(provider: Provider, params: dict, betas: list[str]) -> dict:
    """One non-streaming, zero-output Messages call. Returns the usage as a dict."""
    from ora_router.providers import _client

    client = _client(provider)
    if betas:
        message = client.beta.messages.create(**params, betas=betas)
    else:
        message = client.messages.create(**params)
    return message.usage.model_dump()

"""Command line: serve, keygen, check, report."""

from __future__ import annotations

import argparse
import hashlib
import logging
import secrets
import sys

from ora_router import config as config_mod
from ora_router.ledger import Ledger


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="ora-router", description="Self-hosted OpenRouter-compatible gateway")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("serve", "check", "report"):
        p = sub.add_parser(name)
        p.add_argument("--config", default="config.toml")
        if name == "report":
            p.add_argument("--hours", type=float, default=24.0)
    kg = sub.add_parser("keygen", help="create a client key; prints the token once")
    kg.add_argument("name")
    kg.add_argument("--tenant", default="default")
    args = ap.parse_args(argv)

    if args.cmd == "keygen":
        token = "sk-ora-" + secrets.token_urlsafe(36)
        print(f"# Token for {args.name} (shown once; store it in the agent's secret store):\n# {token}\n")
        print(f"[keys.{args.name}]\ntoken_sha256 = \"{hashlib.sha256(token.encode()).hexdigest()}\"")
        print(f"tenant = \"{args.tenant}\"\ndata_class = \"internal\"\nallow_models = [\"*\"]")
        return 0

    try:
        cfg = config_mod.load(args.config)
    except (config_mod.ConfigError, OSError, TypeError) as e:
        print(f"config error: {e}", file=sys.stderr)
        return 2

    if args.cmd == "check":
        for prov in cfg.providers.values():
            state = "set" if prov.api_key() else ("not needed" if not prov.api_key_env else "MISSING")
            print(f"provider {prov.name}: kind={prov.kind} clearance={prov.max_data_class} key={state}")
        print(f"{len(cfg.keys)} key(s), {len(cfg.routes)} route(s): config OK")
        return 0

    if args.cmd == "report":
        rows = Ledger(cfg.ledger).summary(hours=args.hours)
        if not rows:
            print("no calls recorded in this window")
            return 0
        print(f"{'key':14}{'model':34}{'calls':>7}{'cost $':>10}{'$/hour':>9}{'cache hit %':>13}{'cold':>6}")
        for r in rows:
            print(f"{r['key'][:13]:14}{(r['model'] or '-')[:33]:34}{r['calls']:>7}{r['cost_usd']:>10.4f}"
                  f"{r['usd_per_hour']:>9.4f}{r['cache_hit_pct']:>13.1f}{r['cold_calls']:>6}")
        return 0

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    from ora_router.server import build_server

    if cfg.host not in ("127.0.0.1", "::1", "localhost"):
        logging.getLogger("ora_router").warning(
            "listening on %s without TLS: expose this port only on a private network (Tailscale, VPC)", cfg.host)
    srv = build_server(cfg)
    logging.getLogger("ora_router").info("ora-router listening on http://%s:%d", cfg.host, cfg.port)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

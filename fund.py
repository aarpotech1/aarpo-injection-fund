#!/usr/bin/env python3
"""
AARPO Injection Fund - controller. House code, Python stdlib only.

THE MODEL (the Captain's ruling, Dec 23, 2026):
  Machines mine to their OWNER'S OWN wallet. The fund takes a 1% cut:
  1 minute in every 100 mines to the fund's wallet. The engine (XMRig)
  separately takes its own built-in 1% dev donate. THE SPLIT, printed in
  plain words on the invitation cookie and the Settings screen:

    Of every 100 minutes your machine mines:
      99 minutes mine to your own wallet.
      1 minute mines to the AARPO Injection Fund - the fund's 1% cut.
      The engine's makers take their own built-in 1% of mining time,
      on all minutes.
    Of everything your machine earns: about 98% is yours, about 1%
    goes to the fund, about 1% goes to the engine's makers.
    Total taken: about 2%. Every slice is named. Nothing stacks silently.

What she does:
  1. FIRST RUN on the owner's own machine: generates the owner's Monero
     wallet locally (fund_wallet.py) into fund-data/, owner-only
     permissions. Keys never leave this machine. This program never
     transmits keys anywhere. There is no key material in any config.
  2. Writes the XMRig configs (pool: MoneroOcean) - one per mining
     target (owner / fund) - and time-slices the engine between them
     on the 100-minute cycle above. Every switch is written to her log.
  3. Polls the engine's local API and MoneroOcean's public stats, and
     writes panel/status.json with REAL numbers only. Unavailable
     numbers are null; the panel says STANDBY. Nothing is invented.
  4. Serves the panel at http://127.0.0.1:8737/ and keeps her own data
     log (fund-data/data-log.jsonl).
  5. Measures her own band the BT way: connect time to the pool host,
     and the send/receive time of the stats call, timed and logged.

The fund's address is PUBLIC (an address is safe to share). It is read
from fund-data/FUND-address.txt when present. If no fund address is set,
the cut is NOT armed and the panel says so - she mines 100% to the
owner and hides nothing about it.

Usage:
  python3 fund.py                    # normal run (OWNER wallet)
  python3 fund.py --test             # bench proof: labeled TEST wallets
  python3 fund.py --stop-after 240   # stop cleanly after N seconds
  python3 fund.py --test-cycle 120:30  # BENCH ONLY: compress the cycle
                                     # (cycle:fund seconds) to prove the
                                     # switch. Production is 6000:60.
"""

import json
import os
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "fund-data")
PANEL = os.path.join(HERE, "panel")
ENGINE = os.path.join(HERE, "engine", "xmrig")
POOL_URL = "gulf.moneroocean.stream:10128"
POOL_HOST = "gulf.moneroocean.stream"
XMRIG_API = "http://127.0.0.1:18080/1/summary"
MO_STATS = "https://api.moneroocean.stream/miner/{addr}/stats"
PANEL_PORT = 8737

# The fund's cut, as named config - the Captain's ruling, Dec 23, 2026.
FUND_CUT_CYCLE_SECONDS = 6000        # 100 minutes
FUND_CUT_FUND_SECONDS = 60           # 1 minute in 100 = 1%
ENGINE_DONATE_PERCENT = 1            # XMRig's own built-in default, named

STOP = threading.Event()
_lock = threading.Lock()
_status = {
    "program": "AARPO Injection Fund",
    "started_at": None,
    "wallet_label": None,
    "wallet_address": None,
    "pool_url": POOL_URL,
    "engine_donate_percent": ENGINE_DONATE_PERCENT,
    "fund_cut": {"percent": 1, "armed": False, "fund_address": None,
                 "active_now": False, "cycle_seconds": FUND_CUT_CYCLE_SECONDS,
                 "fund_seconds": FUND_CUT_FUND_SECONDS,
                 "owner_seconds": 0, "fund_seconds_done": 0},
    "mining_to": None,
    "hashrate": {"s10": None, "s60": None, "m15": None, "highest": None},
    "threads": [],
    "shares_good": None,
    "shares_total": None,
    "hashes_total": None,
    "difficulty": None,
    "pool_ping_ms": None,
    "pool_uptime_s": None,
    "pool_stats": None,
    "band": {"ping_ms": None, "fetch_ms": None},
    "engine_running": False,
    "updated_at": None,
}


def log_event(kind, detail):
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "kind": kind, "detail": detail}
    with _lock:
        with open(os.path.join(DATA, "data-log.jsonl"), "a") as f:
            f.write(json.dumps(rec) + "\n")
    return rec


def write_status():
    with _lock:
        _status["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        snap = dict(_status)
        snap["fund_cut"] = dict(_status["fund_cut"])
    tmp = os.path.join(PANEL, "status.json.tmp")
    with open(tmp, "w") as f:
        json.dump(snap, f, indent=2)
    os.replace(tmp, os.path.join(PANEL, "status.json"))
    try:
        with open(os.path.join(DATA, "data-log.jsonl")) as f:
            lines = f.readlines()[-40:]
        with open(os.path.join(PANEL, "logtail.json"), "w") as f:
            json.dump([json.loads(x) for x in lines if x.strip()], f, indent=2)
    except FileNotFoundError:
        pass


def pick_wallet(test_mode):
    os.makedirs(DATA, exist_ok=True)
    import fund_wallet
    if test_mode:
        p = os.path.join(DATA, "TEST-wallet.json")
        if not os.path.exists(p):
            fund_wallet.write_wallet(p, "TEST WALLET - bench proof only - "
                                        "not the Captain's wallet")
        return p, "TEST WALLET (bench proof only)"
    p = os.path.join(DATA, "OWNER-wallet.json")
    if not os.path.exists(p):
        fund_wallet.write_wallet(p, "OWNER WALLET - generated on this machine "
                                    "at first run")
        log_event("wallet", "OWNER wallet generated locally on this machine")
    return p, "OWNER WALLET"


def pick_fund_address(test_mode):
    """The fund's PUBLIC address. Sources, in order: fund-data/FUND-address.txt;
    in test mode, the labeled TEST fund wallet. None -> cut not armed."""
    p = os.path.join(DATA, "FUND-address.txt")
    if os.path.exists(p):
        addr = open(p).read().strip()
        if addr:
            return addr, "fund-data/FUND-address.txt"
    if test_mode:
        tp = os.path.join(DATA, "TEST-fund-wallet.json")
        if os.path.exists(tp):
            with open(tp) as f:
                return json.load(f)["address"], "TEST fund wallet (bench only)"
    return None, None


def write_engine_config(address, tag):
    cfg = {
        "api": {"id": None, "worker-id": f"aarpo-fund-{tag}"},
        "http": {"enabled": True, "host": "127.0.0.1", "port": 18080,
                 "access-token": None, "restricted": True},
        "autosave": False,
        "background": False,
        "colors": False,
        "title": True,
        "randomx": {"init": -1, "init-avx2": -1, "mode": "auto",
                    "1gb-pages": False, "rdmsr": True, "wrmsr": True,
                    "cache_qos": False, "numa": True, "scratchpad_prefetch_mode": 1},
        "cpu": {"enabled": True, "huge-pages": True, "huge-pages-jit": False,
                "hw-aes": None, "priority": None, "memory-pool": False,
                "yield": True, "asm": True},
        "opencl": {"enabled": False},
        "cuda": {"enabled": False},
        "donate-level": ENGINE_DONATE_PERCENT,
        "donate-over-proxy": 1,
        "log-file": os.path.join(DATA, f"xmrig-{tag}.log"),
        "pools": [{
            "algo": "rx/0",
            "coin": None,
            "url": POOL_URL,
            "user": address,
            "pass": f"aarpo-fund-{tag}",
            "rig-id": "aarpo-injection-fund",
            "nicehash": False,
            "keepalive": True,
            "enabled": True,
            "tls": False,
            "daemon": False,
        }],
        "retries": 5,
        "retry-pause": 5,
        "print-time": 30,
        "health-print-time": 60,
        "user-agent": "AARPO-Injection-Fund/1.0 (XMRig engine)",
    }
    path = os.path.join(DATA, f"xmrig-config-{tag}.json")
    with open(path, "w") as f:
        json.dump(cfg, f, indent=2)
    return path


class Engine:
    """Runs XMRig and time-slices her between the owner's wallet and the
    fund's wallet on the Captain's cycle. Every switch is logged."""

    def __init__(self, owner_cfg, fund_cfg, cycle_s, fund_s):
        self.cfgs = {"owner": owner_cfg, "fund": fund_cfg}
        self.cycle_s = cycle_s
        self.fund_s = fund_s
        self.proc = None
        self.target = None

    def _start(self, target):
        self.proc = subprocess.Popen([ENGINE, "-c", self.cfgs[target]],
                                     stdout=subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL)
        self.target = target
        with _lock:
            _status["mining_to"] = target
            _status["fund_cut"]["active_now"] = (target == "fund")
        log_event("engine-start", {"target": target, "pid": self.proc.pid,
                                   "config": self.cfgs[target]})

    def _stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        log_event("engine-stop", {"target": self.target,
                                  "returncode": None if not self.proc
                                  else self.proc.returncode})
        self.proc = None

    def run(self):
        t0 = time.time()
        self._start("owner")
        while not STOP.is_set():
            if self.proc.poll() is not None:
                log_event("engine-exit", {"target": self.target,
                                          "returncode": self.proc.returncode})
                # engine died; restart on the same target after a breath
                STOP.wait(5)
                if not STOP.is_set():
                    self._start(self.target)
                continue
            elapsed = time.time() - t0
            pos = elapsed % self.cycle_s
            want = "fund" if (self.cfgs["fund"] and
                              pos >= self.cycle_s - self.fund_s) else "owner"
            if want != self.target:
                log_event("fund-cut-switch",
                          {"from": self.target, "to": want,
                           "cycle_second": round(pos, 1),
                           "note": "the fund's 1% - 1 minute in 100"
                                   if want == "fund" else "back to the owner"})
                self._stop()
                self._start(want)
                t0 = time.time() - (0 if want == "owner" else
                                     self.cycle_s - self.fund_s)
            with _lock:
                if self.target == "fund":
                    _status["fund_cut"]["fund_seconds_done"] += 1
                else:
                    _status["fund_cut"]["owner_seconds"] += 1
            STOP.wait(1)
        self._stop()


def fetch_json(url, timeout=10):
    t0 = time.time()
    req = urllib.request.Request(url, headers={"User-Agent": "AARPO-Injection-Fund/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read().decode("utf-8", "replace"))
    return data, (time.time() - t0) * 1000.0


def ping_ms(host):
    """Application-level reachability timing (TCP connect), the BT way:
    honestly a connect time, not an ICMP echo."""
    t0 = time.time()
    try:
        with socket.create_connection((host, 10128), timeout=5):
            return (time.time() - t0) * 1000.0
    except OSError:
        return None


def poller(address):
    last_stats = 0
    while not STOP.is_set():
        try:
            d, _ = fetch_json(XMRIG_API, timeout=5)
            hr = d.get("hashrate", {}) or {}
            res = d.get("results", {}) or {}
            conn = d.get("connection", {}) or {}
            tot = hr.get("total", [None] * 3)
            with _lock:
                _status["engine_running"] = True
                _status["hashrate"] = {
                    "s10": tot[0] if len(tot) > 0 else None,
                    "s60": tot[1] if len(tot) > 1 else None,
                    "m15": tot[2] if len(tot) > 2 else None,
                    "highest": hr.get("highest"),
                }
                _status["threads"] = [
                    {"hashrate": t[0]} for t in hr.get("threads", []) if t]
                _status["shares_good"] = res.get("shares_good")
                _status["shares_total"] = res.get("shares_total")
                _status["hashes_total"] = res.get("hashes_total")
                _status["difficulty"] = res.get("diff_current")
                _status["pool_ping_ms"] = conn.get("ping")
                _status["pool_uptime_s"] = conn.get("uptime")
        except Exception:
            with _lock:
                _status["engine_running"] = False
        now = time.time()
        if now - last_stats > 120:
            last_stats = now
            p = ping_ms(POOL_HOST)
            try:
                stats, fetch_ms = fetch_json(MO_STATS.format(addr=address), timeout=15)
                with _lock:
                    _status["pool_stats"] = stats
                    _status["band"] = {"ping_ms": p, "fetch_ms": round(fetch_ms, 1)}
                log_event("pool-stats", {
                    "ping_ms": None if p is None else round(p, 1),
                    "fetch_ms": round(fetch_ms, 1),
                    "hash": stats.get("hash"),
                    "amtDue": stats.get("amtDue"),
                    "amtPaid": stats.get("amtPaid"),
                })
            except Exception as e:
                with _lock:
                    _status["band"] = {"ping_ms": p, "fetch_ms": None}
                log_event("pool-stats-error", str(e)[:120])
        write_status()
        STOP.wait(5)


def serve_panel():
    os.chdir(PANEL)
    httpd = ThreadingHTTPServer(("127.0.0.1", PANEL_PORT), SimpleHTTPRequestHandler)
    httpd.daemon_threads = True
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def main():
    test_mode = "--test" in sys.argv
    stop_after = None
    if "--stop-after" in sys.argv:
        stop_after = int(sys.argv[sys.argv.index("--stop-after") + 1])
    cycle_s, fund_s = FUND_CUT_CYCLE_SECONDS, FUND_CUT_FUND_SECONDS
    bench_cycle = "--test-cycle" in sys.argv
    if bench_cycle:
        c = sys.argv[sys.argv.index("--test-cycle") + 1]
        cycle_s, fund_s = (int(x) for x in c.split(":"))

    wallet_path, label = pick_wallet(test_mode)
    with open(wallet_path) as f:
        address = json.load(f)["address"]
    fund_address, fund_src = pick_fund_address(test_mode)

    with _lock:
        _status["started_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        _status["wallet_label"] = label
        _status["wallet_address"] = address
        _status["fund_cut"].update({
            "armed": fund_address is not None,
            "fund_address": fund_address,
            "cycle_seconds": cycle_s,
            "fund_seconds": fund_s,
        })
    log_event("start", {"mode": "test" if test_mode else "owner",
                        "wallet_label": label, "pool": POOL_URL,
                        "fund_cut_armed": fund_address is not None,
                        "fund_address_source": fund_src,
                        "cycle": f"{cycle_s}:{fund_s}",
                        "bench_cycle": bench_cycle})

    owner_cfg = write_engine_config(address, "owner")
    fund_cfg = write_engine_config(fund_address, "fund") if fund_address else None

    if not os.path.exists(ENGINE):
        print("ENGINE MISSING at", ENGINE)
        print("Run the house updater first (house_updater.py) - she fetches "
              "the engine layer from the house.")
        return 2

    httpd = serve_panel()
    print(f"Panel: http://127.0.0.1:{PANEL_PORT}/  (this machine only)")
    print(f"Wallet: {label}  {address}")
    print(f"Pool:   {POOL_URL}  (MoneroOcean, 0% fee, min payout 0.003 XMR)")
    print("THE SPLIT: 99 of 100 minutes to the owner's wallet; 1 minute in "
          "100 to the fund (the fund's 1% cut); the engine's makers take "
          "their own built-in 1% of mining time. Total taken: about 2%.")
    if fund_address:
        print(f"Fund cut: ARMED - fund address {fund_address} (from {fund_src})")
    else:
        print("Fund cut: NOT ARMED - no fund address set; she mines 100% to "
              "the owner and the panel says so.")

    engine = Engine(owner_cfg, fund_cfg, cycle_s, fund_s)
    et = threading.Thread(target=engine.run, daemon=True)
    et.start()
    pt = threading.Thread(target=poller, args=(address,), daemon=True)
    pt.start()

    def shutdown(*_):
        STOP.set()

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    t0 = time.time()
    try:
        while not STOP.is_set():
            if stop_after and time.time() - t0 > stop_after:
                log_event("stop", {"reason": f"--stop-after {stop_after}s"})
                break
            time.sleep(1)
    finally:
        STOP.set()
        et.join(timeout=15)
        write_status()
        log_event("shutdown", {})
        httpd.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())

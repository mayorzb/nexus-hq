"""24-hour candle archive (eval-4 Phase 0). Separate from the eval-2 labeller: it never reads or writes labels.csv,
and the eval-2 candle files in data_v15/candles stay exactly as they are (immutable eval-2 records).

    python3 candles24.py --data data_v15 [--max 40] [--backfill-pairs] [--dry-run]

For every sighting in the eval-5 population (each mint's first liquid sighting aged >= 3h; see aged_first) whose
24h window has ended, fetch 1-minute candles from
t0 - 15 min to t0 + 2 + 1440 + 10 min from GeckoTerminal (pages of up to 1000, walking back with
before_timestamp = oldest - 1), and write them ONCE to candles24/<YYYYMM>/<sighting_id>.json.gz.
  - Queue: oldest due first (GeckoTerminal keeps free minute history for about 6 months), at most --max per run.
  - Backoff: its own pacing (default 6 s per call, about 10 calls/min, the keyless guidance), exponential retry on
    429/5xx/network errors (3 tries), then the sighting stays queued for the next run. Never a bare except-pass:
    every failure is a typed result written to the manifest.
  - Write-once: hard link from a temp file, so an existing file is never overwritten (FileExistsError).
  - Deterministic bytes: sorted JSON, gzip mtime 0.
  - Manifest (candles24/manifest.csv, append-only, kept in git): one row per attempt. Status:
      ok        full window covered (a candle within 16 min of the window end)
      partial   candles stop early (pool went quiet or died inside the 24h); file written, usable up to its end
      empty     GeckoTerminal returned no candles for the window (pool unknown/purged); no file
      failed    network/HTTP error after retries; retried next run
      untestable  failed MAX_ATTEMPTS times, or older than HISTORY_DAYS when first attempted; final
  - The blobs are NOT committed: candles24/*/ is git-ignored and scripts/archive_candles24.sh moves each run's new
    files into a GitHub Release asset (candles24-YYYY-MM), recording the asset name in the manifest.
"""
import argparse, csv, gzip, hashlib, io, json, os, sys, tempfile, time, urllib.error
from datetime import datetime, timedelta, timezone

ENTRY_DELAY_MIN, HORIZON_MIN, BUFFER_MIN, PRE_MIN = 2, 1440, 10, 15
WINDOW_END_MIN = ENTRY_DELAY_MIN + HORIZON_MIN + BUFFER_MIN       # 1452 min after t0
END_TOL_MIN = 16
PAGE = 1000
MAX_PAGES = 4
MAX_ATTEMPTS = 5
HISTORY_DAYS = 175                                                  # stay inside the free ~6-month window
PACE_S = 15.0                   # same budget as the scanner's GeckoTerminal limiter (nexus_v15.GECKO_INTERVAL_S)
RETRIES = 3
MANIFEST_COLS = ["attempted_at", "sighting_id", "pool", "t0", "status", "n_candles", "first_ts", "last_ts",
                 "pages", "sha256", "file", "asset", "detail"]
GECKO = "https://api.geckoterminal.com/api/v2"


HTTP_EVENTS = {}                                                    # status/error -> count, printed in the run log


def _note(k):
    HTTP_EVENTS[k] = HTTP_EVENTS.get(k, 0) + 1


class FetchError(Exception):
    """Typed network/HTTP failure after retries (kept as a manifest row, never swallowed)."""


def iso(t):
    return t.astimezone(timezone.utc).isoformat(timespec="seconds")


def parse(s):
    t = datetime.fromisoformat(s)
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def default_getter(url):
    import concept_scorer_v1_4 as legacy                 # shares the scanner's per-host limiter and 429 handling
    return legacy.get_json(url)


def paced(getter, pace_s=PACE_S, sleep=time.sleep, retries=RETRIES):
    last = [0.0]

    def get(url):
        for k in range(retries):
            wait = last[0] + pace_s - time.monotonic()
            if wait > 0:
                sleep(wait)
            last[0] = time.monotonic()
            try:
                out = getter(url)
                _note("200")
                return out
            except urllib.error.HTTPError as e:
                _note(str(e.code))
                if e.code == 404:
                    return {"data": {"attributes": {"ohlcv_list": []}}}     # pool unknown to GeckoTerminal = empty
                if e.code != 429 and e.code < 500:
                    raise FetchError(f"HTTP {e.code}") from e
                err = f"HTTP {e.code}"
            except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
                _note(type(e).__name__ + (": 403 proxy" if "403" in str(e) else ""))
                err = f"{type(e).__name__}: {str(e)[:80]}"
            sleep(min(60, pace_s * 2 ** (k + 1)))
        raise FetchError(f"gave up after {retries} tries: {err}")
    return get


def fetch_window(pool, t0, get):
    """-> (candles sorted by ts, pages). Candles = [ts, o, h, l, c, v] within [t0 - PRE, t0 + WINDOW_END]; v = volume in
       USD as GeckoTerminal reports it (from 17 Dec 2026; earlier blobs are write-once and hold [ts, o, h, l, c])."""
    lo, hi = int(t0 - PRE_MIN * 60), int(t0 + WINDOW_END_MIN * 60)
    before, got, pages = hi, {}, 0
    while pages < MAX_PAGES:
        url = (f"{GECKO}/networks/solana/pools/{pool}/ohlcv/minute?aggregate=1&limit={PAGE}"
               f"&before_timestamp={before}&currency=usd")
        d = get(url)
        pages += 1
        rows = ((d.get("data") or {}).get("attributes") or {}).get("ohlcv_list") or []
        rows = [r for r in rows if len(r) >= 5]
        for r in rows:
            ts = int(r[0])
            if lo <= ts <= hi:
                got[ts] = [ts] + [float(x) for x in r[1:6]]   # o, h, l, c (+ volume USD when GeckoTerminal sends it)
        if not rows:
            break
        oldest = min(int(r[0]) for r in rows)
        if oldest <= lo or len(rows) < PAGE:
            break
        before = oldest - 1
    return [got[k] for k in sorted(got)], pages


def blob(payload):
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0) as g:
        g.write(raw)
    return buf.getvalue()


def write_once(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path))
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.link(tmp, path)                      # raises FileExistsError: an archived window is never rewritten
    finally:
        os.unlink(tmp)


def read_csv(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def append_manifest(path, rows):
    new = not os.path.exists(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=MANIFEST_COLS, lineterminator="\n")
        if new:
            w.writeheader()
        w.writerows(rows)


def state(manifest_rows):
    """sighting_id -> (final status or None, failed attempts)."""
    out = {}
    for r in manifest_rows:
        st, n = out.get(r["sighting_id"], (None, 0))
        if r["status"] in ("ok", "partial", "empty", "untestable"):
            st = r["status"]
        elif r["status"] == "failed":
            n += 1
        out[r["sighting_id"]] = (st, n)
    return out


def aged_first(S):
    """eval-5 population: each mint's FIRST sighting that is liquid (b0_liquid = 1) and aged >= 3h, with a pool,
       whatever label_this says (mints first seen young are included at their first aged sighting)."""
    out, seen = [], set()
    for s in sorted(S, key=lambda s: (s["seen_at"], s["sighting_id"])):
        try:
            aged = float(s.get("age_h") or "nan") >= 3.0
        except ValueError:
            aged = False
        if aged and s.get("b0_liquid") == "1" and s.get("pool") and s["mint"] not in seen:
            seen.add(s["mint"])
            out.append(s)
    return out


def queue(data, now, only=None):
    """only=None -> eval-5 population (aged_first). only=set of sighting_ids -> exactly those rows (backfill)."""
    S = read_csv(os.path.join(data, "sightings.csv"))
    if only is None:
        rows, fc = aged_first(S), set()
        for s in sorted(S, key=lambda s: (s["seen_at"], s["sighting_id"])):     # + each mint's FIRST candidate
            if s.get("decision") == "CANDIDATE" and s.get("pool") and s["mint"] not in fc:   # sighting (paired test)
                fc.add(s["mint"])
                rows.append(s)
    else:
        rows = [s for s in S if s["sighting_id"] in only and s.get("pool")]
    seen, q = set(), []
    for s in rows:
        if s["sighting_id"] in seen:
            continue
        seen.add(s["sighting_id"])
        t0 = parse(s["seen_at"])
        if t0 + timedelta(minutes=WINDOW_END_MIN + 2) <= now:
            q.append((t0, s["sighting_id"], s["pool"]))
    return sorted(q)


def run(data, now=None, max_n=40, only=None, get=None, dry_run=False):
    now = now or datetime.now(timezone.utc)
    root = os.path.join(os.path.dirname(os.path.abspath(data)) if data else ".", "candles24")
    man = os.path.join(root, "manifest.csv")
    st = state(read_csv(man))
    todo, summary = [], {"due": 0, "already_final": 0, "queued": 0, "too_old": 0}
    for t0, sid, pool in queue(data, now, only):
        summary["due"] += 1
        fin, fails = st.get(sid, (None, 0))
        if fin:
            summary["already_final"] += 1
            continue
        if (now - t0).days > HISTORY_DAYS:
            summary["too_old"] += 1
        todo.append((t0, sid, pool, fails))
    summary["queued"] = len(todo)
    if dry_run:
        return summary, []
    get = get or paced(default_getter)
    rows = []
    for t0, sid, pool, fails in todo[:max_n]:
        row = {"attempted_at": iso(now), "sighting_id": sid, "pool": pool, "t0": iso(t0), "n_candles": 0,
               "first_ts": "", "last_ts": "", "pages": 0, "sha256": "", "file": "", "asset": "", "detail": ""}
        if (now - t0).days > HISTORY_DAYS:
            rows.append(dict(row, status="untestable", detail=f"older than {HISTORY_DAYS} days at first attempt"))
            continue
        try:
            cs, pages = fetch_window(pool, t0.timestamp(), get)
        except FetchError as e:
            final = fails + 1 >= MAX_ATTEMPTS
            rows.append(dict(row, status="untestable" if final else "failed", detail=str(e)[:150]))
            continue
        row["pages"] = pages
        if not cs:
            rows.append(dict(row, status="empty", detail="no candles in the 24h window"))
            continue
        end = t0.timestamp() + WINDOW_END_MIN * 60
        status = "ok" if cs[-1][0] >= end - END_TOL_MIN * 60 else "partial"
        data_b = blob({"sighting_id": sid, "pool": pool, "t0": iso(t0), "window_min": [-PRE_MIN, WINDOW_END_MIN],
                       "fields": ["ts", "o", "h", "l", "c", "v_usd"][:len(cs[0]) if cs else 6], "candles": cs})
        rel = os.path.join(t0.strftime("%Y%m"), f"{sid}.json.gz")
        try:
            write_once(os.path.join(root, rel), data_b)
        except FileExistsError:
            rows.append(dict(row, status="failed", detail="file exists but manifest has no final row: check by hand"))
            continue
        rows.append(dict(row, status=status, n_candles=len(cs), first_ts=cs[0][0], last_ts=cs[-1][0],
                         sha256=hashlib.sha256(data_b).hexdigest(), file=rel))
    append_manifest(man, rows)
    return summary, rows


def pair_sightings(data):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import nexus_eval3 as e3
    _, _, _, comp = e3.build(data)
    return sorted({s["sighting_id"] for p in comp for s in p})


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data_v15")
    ap.add_argument("--max", type=int, default=40)
    ap.add_argument("--backfill-pairs", action="store_true", help="only the sightings in the eval-2 complete pairs")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    only = set(pair_sightings(a.data)) if a.backfill_pairs else None
    summary, rows = run(a.data, max_n=a.max, only=only, dry_run=a.dry_run)
    counts = {}
    for r in rows:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    try:
        import concept_scorer_v1_4 as legacy
        inner = dict(legacy.STATS)                  # get_json's own 429 retry happens inside one paced call
    except Exception as e:                          # stats are diagnostics only; their absence is reported, not hidden
        inner = {"unavailable": type(e).__name__}
    print(json.dumps({"summary": summary, "this_run": counts, "http_events": HTTP_EVENTS, "get_json_stats": inner},
                     sort_keys=True))
    return 1 if counts.get("failed") and not (counts.get("ok") or counts.get("partial")) else 0


if __name__ == "__main__":
    sys.exit(main())

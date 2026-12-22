"""Build many independent solids at once, with a time limit per solid and a cache on disk.

    from cadanything.parallel import pmap
    results = pmap(rounded_job, [args1, args2, ...], workers=12, timeout=60, cache_dir="examples/x/.cache")
    # results[i] is func(*args_i), or None when it failed or ran out of time (then build a simpler fallback)

OpenCascade runs one solid per core; a scene of a few hundred parts builds 6 to 8 times faster on a laptop. A cached
result is reused when the function's name and its arguments are byte for byte the same, so a rebuild only redoes what
changed. `func` must be importable by the workers (a module function, not one defined in a script).
"""
from __future__ import annotations

import hashlib
import os
import pickle
import time
from pathlib import Path


def _key(func, args):
    return hashlib.sha1(pickle.dumps((func.__module__, func.__name__, args), protocol=4)).hexdigest()


def pmap(func, items, workers=None, timeout=60.0, cache_dir=None, log=print):
    import multiprocessing as mp
    items = list(items)
    out = [None] * len(items)
    keys = [_key(func, a) for a in items]
    cache = Path(cache_dir) if cache_dir else None
    todo = []
    for i, k in enumerate(keys):
        f = cache / f"{k}.pkl" if cache else None
        if f is not None and f.exists():
            try:
                out[i] = pickle.loads(f.read_bytes())
                continue
            except Exception:
                pass
        todo.append(i)
    if todo:
        if cache:
            cache.mkdir(parents=True, exist_ok=True)
        n = workers or max(1, (os.cpu_count() or 2) - 4)
        t0 = time.time()
        ctx = mp.get_context("spawn")
        pool = ctx.Pool(min(n, len(todo)))
        try:
            jobs = {i: pool.apply_async(func, items[i]) for i in todo}
            late = 0
            for i, j in jobs.items():
                left = max(1.0, timeout - (time.time() - t0) + timeout * len(todo) / n)   # a total budget, spread out
                try:
                    out[i] = j.get(timeout=min(left, timeout * 4))
                    if cache:
                        (cache / f"{keys[i]}.pkl").write_bytes(pickle.dumps(out[i], protocol=4))
                except Exception:
                    late += 1
                    out[i] = None
            log(f"pmap: {len(todo)} built on {n} cores in {time.time() - t0:.0f} s, {len(items) - len(todo)} from the cache, "
                f"{late} failed or too slow")
        finally:
            pool.terminate()
    return out

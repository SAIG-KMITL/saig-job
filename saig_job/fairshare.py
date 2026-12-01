from __future__ import annotations


def decayed_usage(rows: list[tuple[float, float]], now: float, halflife_s: float) -> float:
    return sum(seconds * 0.5 ** ((now - at) / halflife_s) for seconds, at in rows)


def pick_next(
    queued: list[dict],
    usage: dict[str, list[tuple[float, float]]],
    now: float,
    halflife_s: float,
) -> list[dict]:
    by_owner: dict[str, list[dict]] = {}
    for job in sorted(queued, key=lambda job: job["submitted_at"]):
        by_owner.setdefault(job["owner"], []).append(job)
    ranked = sorted(by_owner, key=lambda owner: _rank(by_owner[owner], usage, now, halflife_s))
    return [job for owner in ranked for job in by_owner[owner]]


def _rank(
    jobs: list[dict],
    usage: dict[str, list[tuple[float, float]]],
    now: float,
    halflife_s: float,
) -> tuple[float, float]:
    owner = jobs[0]["owner"]
    return decayed_usage(usage.get(owner, []), now, halflife_s), jobs[0]["submitted_at"]

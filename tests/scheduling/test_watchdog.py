from types import SimpleNamespace

from saig_job.scheduling.watchdog import over_budget

FACTOR = 1.05


def job(job_id: int, vram: float) -> dict:
    return {"id": job_id, "vram": vram}


def gpu(pids: dict[int, float]) -> SimpleNamespace:
    return SimpleNamespace(total_gb=32.0, used_gb=sum(pids.values()), pids=pids)


def test_job_above_vram_times_factor_is_flagged():
    assert over_budget(job(7, 12.0), gpu({100: 13.0}), {100: 7}, FACTOR) == [7]


def test_job_within_budget_is_not_flagged():
    assert over_budget(job(7, 12.0), gpu({100: 12.5}), {100: 7}, FACTOR) == []


def test_other_jobs_pids_are_not_counted():
    state = gpu({100: 12.0, 200: 20.0})
    assert over_budget(job(7, 12.0), state, {100: 7, 200: 8}, FACTOR) == []


def test_pids_are_summed_per_job():
    state = gpu({100: 7.0, 101: 6.0})
    assert over_budget(job(7, 12.0), state, {100: 7, 101: 7}, FACTOR) == [7]

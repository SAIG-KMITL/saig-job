from saig_job.scheduling.fairshare import decayed_usage, pick_next

HALF = 3600.0
NOW = 10_000.0


def job(job_id: int, owner: str, submitted_at: float) -> dict:
    return {"id": job_id, "owner": owner, "submitted_at": submitted_at}


def ids(jobs: list[dict]) -> list[int]:
    return [j["id"] for j in jobs]


def test_decayed_usage_halves_per_halflife():
    assert decayed_usage([(100.0, NOW - HALF)], NOW, HALF) == 50.0


def test_least_used_user_goes_first():
    queued = [job(1, "a", 1.0), job(2, "b", 2.0)]
    usage = {"a": [(500.0, NOW)]}
    assert ids(pick_next(queued, usage, NOW, HALF)) == [2, 1]


def test_old_usage_decays_below_recent_usage():
    queued = [job(1, "a", 1.0), job(2, "b", 2.0)]
    usage = {"a": [(100.0, NOW - HALF)], "b": [(60.0, NOW)]}
    assert ids(pick_next(queued, usage, NOW, HALF)) == [1, 2]


def test_equal_usage_breaks_tie_by_submit_time():
    queued = [job(1, "a", 5.0), job(2, "b", 3.0)]
    assert ids(pick_next(queued, {}, NOW, HALF)) == [2, 1]


def test_jobs_of_one_user_keep_submit_order():
    queued = [job(3, "a", 3.0), job(1, "a", 1.0), job(2, "a", 2.0)]
    assert ids(pick_next(queued, {}, NOW, HALF)) == [1, 2, 3]


def test_empty_queue_returns_empty():
    assert pick_next([], {}, NOW, HALF) == []

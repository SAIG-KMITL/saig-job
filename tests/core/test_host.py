from saig_job.core import host


def test_mem_total_is_converted_from_kb_to_gb():
    meminfo = "MemFree:  100 kB\nMemTotal:       33554432 kB\nMemAvailable: 1 kB\n"
    assert host.parse_mem_total_gb(meminfo) == 32.0


def test_mem_total_rounds_to_one_decimal():
    assert host.parse_mem_total_gb("MemTotal: 16000000 kB\n") == 15.3


def test_mem_total_missing_is_none():
    assert host.parse_mem_total_gb("MemFree: 1 kB\n") is None


def test_mem_total_malformed_value_is_none():
    assert host.parse_mem_total_gb("MemTotal: lots kB\n") is None


def test_unreadable_meminfo_is_none(tmp_path):
    assert host.read_mem_total_gb(tmp_path / "missing") is None


def test_host_resources_reads_cpu_count_and_meminfo(tmp_path, monkeypatch):
    meminfo = tmp_path / "meminfo"
    meminfo.write_text("MemTotal: 8388608 kB\n")
    monkeypatch.setattr(host.os, "cpu_count", lambda: 12)
    assert host.host_resources(meminfo) == {"cpus": 12, "mem_gb": 8.0}

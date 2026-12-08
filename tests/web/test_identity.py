import os
import pwd

import pytest

from saig_job.accounts.identity import Identity, assert_dropped, identity_for

# ============================
# Helpers
# ============================


def current_passwd():
    return pwd.getpwuid(os.getuid())


# ============================
# Tests
# ============================


def test_identity_for_reads_account_and_its_groups():
    current = current_passwd()

    identity = identity_for(current)

    assert identity == Identity(
        current.pw_name,
        current.pw_uid,
        current.pw_gid,
        identity.groups,
        current.pw_dir,
        current.pw_shell,
    )
    assert current.pw_gid in identity.groups


def test_assert_dropped_rejects_wrong_uid():
    with pytest.raises(RuntimeError):
        assert_dropped(os.getuid() + 1, os.getgid())


@pytest.mark.skipif(os.geteuid() == 0, reason="root can always setuid(0)")
def test_assert_dropped_accepts_current_unprivileged_identity():
    assert_dropped(os.getuid(), os.getgid())

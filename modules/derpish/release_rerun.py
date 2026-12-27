"""Save vacancies for the first pending group until its whole party fits."""
from ticketing import make_queue, replay_releases


def make_release_rerun(compiled=False):
    """Build a simulation returning (accepted ranks, pending ranks, free) per release.

    Each release is one recorded count. Accepted groups consume seats immediately.
    Groups have the same contract as make_queue. No bookings are written.
    """
    queue = make_queue(compiled, strict=True)
    return replay_releases(queue)

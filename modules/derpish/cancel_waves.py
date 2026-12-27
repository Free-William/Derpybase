"""Replay immediate offers in recorded cancellation order, retaining skipped groups."""
from ticketing import make_queue, replay_releases


def make_cancel_waves(compiled=False):
    """Build a simulation returning (accepted ranks, pending ranks, free) per release.

    Each release is one recorded count. Accepted groups consume seats immediately.
    Groups have the same contract as make_queue. No bookings are written.
    """
    queue = make_queue(compiled)
    return replay_releases(queue)

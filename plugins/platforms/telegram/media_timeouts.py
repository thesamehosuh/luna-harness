"""Bounded Telegram upload budgets shared by gateway and standalone senders."""


def upload_timeouts(size_bytes: int) -> dict[str, float]:
    # Leave a minute for processing plus transfer time on a slow 128 KiB/s link.
    # Explicit write_timeout overrides PTB's shorter media_write_timeout. Bound
    # both phases so broken connections still fail, and never retry an ambiguous
    # timeout automatically: Telegram may already have accepted the attachment.
    timeout = min(600.0, 60.0 + max(0, size_bytes) / (128 * 1024))
    return {"read_timeout": timeout, "write_timeout": timeout}

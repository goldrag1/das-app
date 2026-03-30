"""Stock Entry doc_events hooks.

With batch-based coil tracking, ERPNext automatically handles batch qty
changes when Manufacture Stock Entries are submitted/cancelled.
No custom weight decrement/restore logic needed.

This module is kept as a placeholder for future non-weight-related hooks
(e.g., scrap warehouse routing, Telegram notifications).
"""


def on_submit(doc, method):
    """Hook: Stock Entry on_submit.

    ERPNext handles batch qty decrement automatically for Manufacture entries.
    """
    pass


def on_cancel(doc, method):
    """Hook: Stock Entry on_cancel.

    ERPNext handles batch qty restore automatically on cancellation.
    """
    pass

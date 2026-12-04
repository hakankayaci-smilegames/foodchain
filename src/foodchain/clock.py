"""The kiosk's notion of 'today'.

Cached GraphRAG answers are keyed by a digest of their context, and certificate states depend on the
date; a moving calendar would silently invalidate answers and change scenarios before the exhibition.
Order: FOODCHAIN_TODAY (YYYY-MM-DD) > dataset.reference_date > the real date.
"""

from __future__ import annotations

import os
from datetime import date


def today() -> date:
    override = os.environ.get("FOODCHAIN_TODAY")
    if override:
        try:
            return date.fromisoformat(override)
        except ValueError:   # a typo must not stop the kiosk; fall back to the dataset date
            pass
    from foodchain import app as store

    reference = (store.SEED.get("dataset") or {}).get("reference_date")
    return date.fromisoformat(reference) if reference else date.today()

"""Dashboard queries over interval_count, stop_event and video coverage. Owned by Ali.

Rules (docs/CONTRACT.md 4.2 and 5.5):
- Group by weekday/hour in settings.LOCAL_TIMEZONE (Asia/Amman).
- An interval has data only if a processed video covers it; otherwise return None,
  never 0 (FR-29).
"""

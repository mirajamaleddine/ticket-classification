"""Interface and implementations for logging triage requests/responses."""
from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from app.utils.errors import sanitize_for_log

logger = logging.getLogger(__name__)

# Truncate message in logs
LOG_MESSAGE_MAX_LEN = 1000


@dataclass
class TriageLogEntry:
    ticket_id: str
    customer_id: str
    message_truncated: str
    category: str
    severity: str
    recommended_team: str
    duration_seconds: float
    success: bool
    error_message: Optional[str] = None


class TriageLogRepository(ABC):
    """Abstract interface for persisting triage logs."""

    @abstractmethod
    def log(self, entry: TriageLogEntry) -> None:
        pass


class FileTriageLogRepository(TriageLogRepository):
    """Lightweight file-based logging for debugging (no DB)."""

    def __init__(self, file_path: Optional[str] = None):
        self._path = Path(file_path or "./data/triage.log")
        self._path.parent.mkdir(parents=True, exist_ok=True)

    def log(self, entry: TriageLogEntry) -> None:
        line = (
            f"ticket_id={entry.ticket_id} customer_id={entry.customer_id} "
            f"category={entry.category} severity={entry.severity} "
            f"team={entry.recommended_team} duration={entry.duration_seconds:.2f}s "
            f"success={entry.success}"
        )
        if entry.error_message:
            line += f" error={entry.error_message[:200]}"
        logger.info("Triage log: %s", line)
        try:
            with open(self._path, "a") as f:
                f.write(line + "\n")
        except OSError as e:
            logger.warning("Could not write to log file %s: %s", self._path, e)


class InMemoryTriageLogRepository(TriageLogRepository):
    """In-memory store for tests or when no persistence is needed."""

    def __init__(self):
        self._entries: list[TriageLogEntry] = []

    def log(self, entry: TriageLogEntry) -> None:
        self._entries.append(entry)
        logger.info(
            "Triage: ticket_id=%s category=%s severity=%s duration=%.2fs success=%s",
            entry.ticket_id,
            entry.category,
            entry.severity,
            entry.duration_seconds,
            entry.success,
        )

    def get_entries(self) -> list[TriageLogEntry]:
        return list(self._entries)


def get_log_repository() -> TriageLogRepository:
    """Factory: use file-based by default; can be switched to SQLite later."""
    from app.core.config import get_settings

    settings = get_settings()
    if settings.log_db_path:
        # Optional: return SQLite-backed repo when implemented
        return FileTriageLogRepository(settings.log_db_path + ".log")
    return FileTriageLogRepository()

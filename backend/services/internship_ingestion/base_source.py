from abc import ABC, abstractmethod
from typing import List, Dict, Any

class BaseSource(ABC):
    """Abstract Base Class for all Internship Sources."""

    def __init__(self, source_name: str, source_type: str = "api", enabled: bool = True):
        self.source_name = source_name
        self.source_type = source_type
        self.enabled = enabled
        self.status = "Idle"
        self.last_sync_at = None
        self.error_message = None
        self.metrics = {
            "total_fetched": 0,
            "total_inserted": 0,
            "total_updated": 0,
            "total_duplicates": 0,
            "total_rejected": 0
        }

    @abstractmethod
    def fetch_raw_listings(self) -> List[Dict[str, Any]]:
        """Fetch raw listing payloads from external source API, feed, or file."""
        pass

    @abstractmethod
    def normalize_listing(self, raw_item: Dict[str, Any]) -> Dict[str, Any]:
        """Convert source-specific raw listing structure to standard normalized dictionary."""
        pass

    def is_configured(self) -> bool:
        """Check if source has all required environment credentials or files."""
        return True

    def get_config(self) -> Dict[str, Any]:
        """Return source configuration details safely (without exposing secrets)."""
        return {
            "source_name": self.source_name,
            "source_type": self.source_type,
            "enabled": self.enabled,
            "is_configured": self.is_configured(),
            "status": self.status,
            "last_sync_at": self.last_sync_at,
            "error_message": self.error_message,
            "metrics": self.metrics
        }

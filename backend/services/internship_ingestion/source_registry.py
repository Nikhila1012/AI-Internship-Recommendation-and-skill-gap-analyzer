from typing import Dict, List, Optional
from services.internship_ingestion.base_source import BaseSource
from services.internship_ingestion.sources.adzuna_source import AdzunaSource
from services.internship_ingestion.sources.unstop_source import UnstopSource

class SourceRegistry:
    """
    Central Registry for managing external internship sources.
    Active external API sources: Adzuna and Unstop.
    """

    def __init__(self):
        self._sources: Dict[str, BaseSource] = {}
        # Register active source instances: Adzuna and Unstop
        self.register(AdzunaSource())
        self.register(UnstopSource())

    def register(self, source: BaseSource):
        """Register a new source adapter."""
        self._sources[source.source_name.upper()] = source

    def get_source(self, source_name: str) -> Optional[BaseSource]:
        """Retrieve a specific source instance by name or alias."""
        if not source_name:
            return None
        target = source_name.strip().upper()
        # Direct key match
        if target in self._sources:
            return self._sources[target]
        # Flexible alias matching (e.g. 'ADZUNA' -> 'ADZUNA_JOBS', 'HIMALAYAS' -> 'HIMALAYAS_JOBS')
        for key, src in self._sources.items():
            if key == target or key.startswith(target) or target.startswith(key.split('_')[0]):
                return src
        return None

    def get_all_sources(self) -> List[BaseSource]:
        """Return list of all registered source adapters."""
        return list(self._sources.values())

    def get_enabled_sources(self) -> List[BaseSource]:
        """Return list of active & enabled source adapters."""
        return [s for s in self._sources.values() if s.enabled]

    def set_source_enabled(self, source_name: str, enabled: bool) -> bool:
        """Enable or disable a specific source adapter."""
        src = self.get_source(source_name)
        if src:
            src.enabled = enabled
            return True
        return False

# Global Singleton Instance
source_registry = SourceRegistry()

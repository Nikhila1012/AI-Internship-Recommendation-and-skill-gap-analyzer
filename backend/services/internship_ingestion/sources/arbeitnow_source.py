import os
import httpx
from typing import List, Dict, Any
from services.internship_ingestion.base_source import BaseSource

class ArbeitnowSource(BaseSource):
    """
    Source Adapter for Arbeitnow Open Job Board API.
    Provides free automated access to tech, software, AI, and student internship listings.
    No API key required.
    """

    def __init__(self):
        enabled = os.getenv("ARBEITNOW_ENABLED", "true").lower() == "true"
        super().__init__(source_name="ARBEITNOW_JOBS", source_type="api", enabled=enabled)
        self.api_url = "https://www.arbeitnow.com/api/job-board-api"

    def is_configured(self) -> bool:
        return True

    def fetch_raw_listings(self) -> List[Dict[str, Any]]:
        raw_items = []
        try:
            response = httpx.get(self.api_url, timeout=15.0)
            if response.status_code == 200:
                data = response.json()
                raw_items = data.get("data", [])
            elif response.status_code == 429:
                self.status = "Rate Limited"
            else:
                self.status = f"HTTP {response.status_code}"
        except Exception as e:
            self.status = "Error"
            self.error_message = str(e)
            print(f"[ArbeitnowSource] Fetch error: {e}")

        return raw_items

    def normalize_listing(self, raw_item: Dict[str, Any]) -> Dict[str, Any]:
        tags = raw_item.get("tags", [])
        if not isinstance(tags, list):
            tags = []

        job_type = "Remote" if raw_item.get("remote") else "On-site / Hybrid"

        return {
            "title": raw_item.get("title", ""),
            "company": raw_item.get("company_name", "Tech Company"),
            "location": raw_item.get("location", "Remote" if raw_item.get("remote") else "Germany / Global"),
            "internship_type": job_type,
            "domain": tags[0] if tags else "Software Engineering",
            "required_skills": tags,
            "education": "B.Tech / BS / CS / Equivalent Degree",
            "duration": "3 - 6 months",
            "description": raw_item.get("description", ""),
            "application_url": raw_item.get("url", ""),
            "source_id": str(raw_item.get("slug", raw_item.get("title", ""))),
            "source_url": raw_item.get("url", ""),
            "deadline": None
        }

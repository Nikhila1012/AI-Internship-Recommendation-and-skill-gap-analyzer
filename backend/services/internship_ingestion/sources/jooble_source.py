import os
import httpx
from typing import List, Dict, Any
from services.internship_ingestion.base_source import BaseSource

class JoobleSource(BaseSource):
    """
    Source Adapter for Jooble REST API.
    Uses official Jooble developer API key.
    """

    def __init__(self):
        enabled = os.getenv("JOOBLE_ENABLED", "false").lower() == "true"
        super().__init__(source_name="JOOBLE_JOBS", source_type="api", enabled=enabled)
        self.api_key = os.getenv("JOOBLE_API_KEY", "")

    def is_configured(self) -> bool:
        return bool(self.api_key)

    def fetch_raw_listings(self) -> List[Dict[str, Any]]:
        if not self.is_configured():
            self.status = "Missing Credentials"
            return []

        raw_items = []
        try:
            url = f"https://jooble.org/api/{self.api_key}"
            payload = {"keywords": "internship", "location": "India"}
            headers = {"Content-Type": "application/json"}
            response = httpx.post(url, json=payload, headers=headers, timeout=12.0)
            if response.status_code == 200:
                data = response.json()
                raw_items.extend(data.get("jobs", []))
            elif response.status_code in [401, 403]:
                self.status = "Authentication Error"
        except Exception as e:
            self.status = "Error"
            self.error_message = str(e)
            print(f"[JoobleSource] Fetch error: {e}")

        return raw_items

    def normalize_listing(self, raw_item: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "title": raw_item.get("title", ""),
            "company": raw_item.get("company", "Company"),
            "location": raw_item.get("location", "India"),
            "internship_type": "Full-Time",
            "domain": "Software Engineering",
            "required_skills": [],
            "education": "Degree",
            "duration": "3 months",
            "description": raw_item.get("snippet", ""),
            "application_url": raw_item.get("link", ""),
            "source_id": str(raw_item.get("id", "")),
            "source_url": raw_item.get("link", ""),
            "deadline": None
        }

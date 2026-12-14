import os
import httpx
from typing import List, Dict, Any
from services.internship_ingestion.base_source import BaseSource

class RemotiveSource(BaseSource):
    """
    Source Adapter for Remotive Public Jobs API.
    Official public developer feed for remote software, AI, and data roles.
    """

    def __init__(self):
        enabled = os.getenv("REMOTIVE_ENABLED", "true").lower() == "true"
        super().__init__(source_name="REMOTIVE_JOBS", source_type="api", enabled=enabled)
        self.api_url = "https://remotive.com/api/remote-jobs"
        self.search_queries = ["intern", "software", "data", "python", "frontend", "backend", "ai", "machine learning"]

    def is_configured(self) -> bool:
        return True  # Remotive requires no API key

    def fetch_raw_listings(self) -> List[Dict[str, Any]]:
        raw_items = []
        try:
            for query in ["intern", "software", "data"]:
                params = {"search": query, "limit": 50}
                response = httpx.get(self.api_url, params=params, timeout=12.0)
                if response.status_code == 200:
                    data = response.json()
                    jobs = data.get("jobs", [])
                    raw_items.extend(jobs)
                elif response.status_code == 429:
                    self.status = "Rate Limited"
                    break
        except Exception as e:
            self.status = "Error"
            self.error_message = str(e)
            print(f"[RemotiveSource] Fetch error: {e}")

        # Deduplicate by raw job ID
        unique_items = {}
        for item in raw_items:
            job_id = str(item.get("id"))
            if job_id not in unique_items:
                unique_items[job_id] = item

        return list(unique_items.values())

    def normalize_listing(self, raw_item: Dict[str, Any]) -> Dict[str, Any]:
        tags = raw_item.get("tags", [])
        if not isinstance(tags, list):
            tags = []

        return {
            "title": raw_item.get("title", ""),
            "company": raw_item.get("company_name", "Tech Company"),
            "location": raw_item.get("candidate_required_location", "Remote"),
            "internship_type": "Remote",
            "domain": raw_item.get("category", "Software Engineering"),
            "required_skills": tags,
            "education": "B.Tech / CS / IT / Any Equivalent",
            "duration": "3 - 6 months",
            "description": raw_item.get("description", ""),
            "application_url": raw_item.get("url", ""),
            "source_id": str(raw_item.get("id", "")),
            "source_url": raw_item.get("url", ""),
            "deadline": None
        }

import os
import httpx
from typing import List, Dict, Any
from services.internship_ingestion.base_source import BaseSource

class JobicySource(BaseSource):
    """
    Source Adapter for Jobicy Public Remote Jobs API.
    Provides free automated access to software, data, and tech listings.
    No API key required.
    """

    def __init__(self):
        enabled = os.getenv("JOBICY_ENABLED", "true").lower() == "true"
        super().__init__(source_name="JOBICY_JOBS", source_type="api", enabled=enabled)
        self.api_url = "https://jobicy.com/api/v2/remote-jobs"

    def is_configured(self) -> bool:
        return True

    def fetch_raw_listings(self) -> List[Dict[str, Any]]:
        raw_items = []
        try:
            params = {"count": 50, "industry": "engineering"}
            response = httpx.get(self.api_url, params=params, timeout=12.0)
            if response.status_code == 200:
                data = response.json()
                raw_items = data.get("jobs", [])
            elif response.status_code == 429:
                self.status = "Rate Limited"
            else:
                self.status = f"HTTP {response.status_code}"
        except Exception as e:
            self.status = "Error"
            self.error_message = str(e)
            print(f"[JobicySource] Fetch error: {e}")

        return raw_items

    def normalize_listing(self, raw_item: Dict[str, Any]) -> Dict[str, Any]:
        job_type = raw_item.get("jobType", "Full-Time")
        if isinstance(job_type, list):
            job_type = ", ".join(job_type)

        return {
            "title": raw_item.get("jobTitle", ""),
            "company": raw_item.get("companyName", "Tech Company"),
            "location": raw_item.get("jobGeo", "Remote"),
            "internship_type": "Remote",
            "domain": raw_item.get("jobCategory", "Software Engineering"),
            "required_skills": raw_item.get("jobExcerpt", "").split()[:5],
            "education": "B.Tech / BS / CS / Equivalent",
            "duration": "3 - 6 months",
            "description": raw_item.get("jobDescription", raw_item.get("jobExcerpt", "")),
            "application_url": raw_item.get("url", ""),
            "source_id": str(raw_item.get("id", "")),
            "source_url": raw_item.get("url", ""),
            "deadline": None
        }

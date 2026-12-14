import os
from datetime import datetime, timedelta, timezone
import httpx
from typing import List, Dict, Any, Optional
from services.internship_ingestion.base_source import BaseSource
from services.internship_taxonomy.query_generator import generate_adzuna_queries

class AdzunaSource(BaseSource):
    """
    Source Adapter for Adzuna Jobs & Internships API.
    Uses taxonomy-driven dynamic query generation for diverse role discovery.
    Strictly filters for currently active/available listings within the freshness window.
    """

    def __init__(self):
        enabled = os.getenv("ADZUNA_ENABLED", "true").lower() == "true"
        super().__init__(source_name="ADZUNA_JOBS", source_type="api", enabled=enabled)
        self.app_id = os.getenv("ADZUNA_APP_ID", "")
        self.app_key = os.getenv("ADZUNA_APP_KEY", "")
        self.sync_cycle = 0
        try:
            self.max_days_old = int(os.getenv("ADZUNA_MAX_DAYS_OLD", "30"))
        except ValueError:
            self.max_days_old = 30

    def is_configured(self) -> bool:
        return bool(self.app_id and self.app_key)

    def verify_listing_availability(self, source_id: str) -> bool:
        """
        Verifies if an Adzuna listing is still active/available on Adzuna.
        If a job has been closed or removed by Adzuna, query returns 0 matches.
        """
        if not self.is_configured() or not source_id:
            return False
        try:
            url = "https://api.adzuna.com/v1/api/jobs/in/search/1"
            params = {
                "app_id": self.app_id,
                "app_key": self.app_key,
                "what": str(source_id),
                "results_per_page": 5
            }
            response = httpx.get(url, params=params, timeout=8.0)
            if response.status_code == 200:
                data = response.json()
                results = data.get("results", [])
                return any(str(item.get("id", "")) == str(source_id) for item in results)
            return False
        except Exception:
            return False

    def fetch_raw_listings(self) -> List[Dict[str, Any]]:
        if not self.is_configured():
            self.status = "Missing Credentials"
            return []

        queries = generate_adzuna_queries(cycle_index=self.sync_cycle, max_queries=10)
        self.sync_cycle += 1

        raw_items = []
        seen_ids = set()
        now_utc = datetime.now(timezone.utc)
        max_age_cutoff = now_utc - timedelta(days=self.max_days_old)

        for q in queries:
            try:
                url = "https://api.adzuna.com/v1/api/jobs/in/search/1"
                params = {
                    "app_id": self.app_id,
                    "app_key": self.app_key,
                    "what": q,
                    "results_per_page": 20,
                    "max_days_old": self.max_days_old,
                    "sort_by": "date"
                }
                response = httpx.get(url, params=params, timeout=12.0)
                if response.status_code == 200:
                    data = response.json()
                    results = data.get("results", [])
                    for item in results:
                        item_id = str(item.get("id", ""))
                        if not item_id or item_id in seen_ids:
                            continue

                        # Verify listing creation date is within allowed active window
                        created_str = item.get("created")
                        if created_str:
                            try:
                                created_dt = datetime.fromisoformat(created_str.replace("Z", "+00:00"))
                                if created_dt < max_age_cutoff:
                                    # Listing is older than maximum freshness window; skip
                                    continue
                            except Exception:
                                pass

                        seen_ids.add(item_id)
                        item["_discovery_query"] = q
                        raw_items.append(item)
                elif response.status_code in (401, 403):
                    self.status = "Authentication Error"
                    break
                elif response.status_code == 429:
                    self.status = "Rate Limited"
                    break
                else:
                    print(f"[AdzunaSource] Query '{q}' returned status {response.status_code}")
            except Exception as e:
                self.status = "Error"
                self.error_message = str(e)
                print(f"[AdzunaSource] Fetch error for query '{q}': {e}")
                break

        return raw_items

    def normalize_listing(self, raw_item: Dict[str, Any]) -> Dict[str, Any]:
        company_dict = raw_item.get("company", {})
        company_name = company_dict.get("display_name", "Tech Company") if isinstance(company_dict, dict) else "Tech Company"

        location_dict = raw_item.get("location", {})
        location_area = location_dict.get("display_name", "India") if isinstance(location_dict, dict) else "India"

        category_dict = raw_item.get("category", {})
        domain_name = category_dict.get("label", "Software Engineering") if isinstance(category_dict, dict) else "Software Engineering"

        # Extract creation timestamp and compute active deadline window
        created_str = raw_item.get("created")
        deadline_str: Optional[str] = None
        if created_str:
            try:
                created_dt = datetime.fromisoformat(created_str.replace("Z", "+00:00"))
                # Active opportunity expires 30 days after posting by default
                deadline_dt = created_dt + timedelta(days=30)
                deadline_str = deadline_dt.isoformat()
            except Exception:
                deadline_str = None

        return {
            "title": raw_item.get("title", ""),
            "company": company_name,
            "location": location_area,
            "internship_type": "On-site / Hybrid",
            "domain": domain_name,
            "required_skills": [],
            "education": "B.Tech / B.E / MCA / BS",
            "duration": "3 - 6 months",
            "description": raw_item.get("description", ""),
            "application_url": raw_item.get("redirect_url", ""),
            "source_id": str(raw_item.get("id", "")),
            "source_url": raw_item.get("redirect_url", ""),
            "discovery_query": raw_item.get("_discovery_query", "internship"),
            "posted_at": created_str,
            "deadline": deadline_str
        }

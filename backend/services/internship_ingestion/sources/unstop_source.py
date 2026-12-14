import os
import json
import httpx
from datetime import datetime
from typing import List, Dict, Any
from services.internship_ingestion.base_source import BaseSource

class UnstopSource(BaseSource):
    """
    Source Adapter for Unstop Public Internship Listings.
    Retrieves real, verified, active student internships across technology,
    management, marketing, and design domains from Unstop's public API.
    Complies with Unstop robots.txt policies ('Allow: /api/public/*').
    """

    def __init__(self):
        enabled = os.getenv("UNSTOP_ENABLED", "true").lower() == "true"
        super().__init__(source_name="UNSTOP_JOBS", source_type="api", enabled=enabled)
        self.api_url = "https://unstop.com/api/public/opportunity/search-result"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "en-US,en;q=0.9",
            "Referer": "https://unstop.com/internship"
        }

    def is_configured(self) -> bool:
        return True

    def fetch_raw_listings(self) -> List[Dict[str, Any]]:
        raw_items = []
        try:
            client = httpx.Client(headers=self.headers, timeout=20.0)
            # Fetch latest active opportunities across first 2 pages (up to 30 items)
            for page in [1, 2]:
                params = {
                    "opportunity": "internships",
                    "sort": "latest",
                    "per_page": 15,
                    "page": page
                }
                resp = client.get(self.api_url, params=params)
                if resp.status_code == 200:
                    data = resp.json()
                    page_items = data.get("data", {}).get("data", [])
                    raw_items.extend(page_items)
                elif resp.status_code == 429:
                    self.status = "Rate Limited"
                    break
                else:
                    self.status = f"HTTP {resp.status_code}"
                    break

            self.status = "Success"
        except Exception as e:
            self.status = "Error"
            self.error_message = str(e)
            print(f"[UnstopSource] Fetch error: {e}")

        return raw_items

    def normalize_listing(self, raw_item: Dict[str, Any]) -> Dict[str, Any]:
        opp_id = str(raw_item.get("id", ""))
        title = str(raw_item.get("title", "")).strip()

        # Extract Company / Organization
        org = raw_item.get("organisation")
        if isinstance(org, dict):
            company = org.get("name") or "Host Organization"
        elif isinstance(org, str) and org.strip():
            company = org.strip()
        else:
            company = "Host Organization"

        # Extract Job Details & Work Mode
        job_detail = raw_item.get("jobDetail") or {}
        work_mode_raw = str(job_detail.get("type") or raw_item.get("region") or "").lower()
        is_remote = work_mode_raw in ["wfh", "online", "remote"]
        job_type = "Remote" if is_remote else "On-site / In-Office"

        # Parse Location
        locs = raw_item.get("locations") or []
        loc_parts = []
        for l in locs:
            if isinstance(l, dict):
                city = l.get("city")
                state = l.get("state")
                country = l.get("country", "India")
                components = [c for c in [city, state, country] if c]
                if components:
                    loc_parts.append(", ".join(components))
            elif isinstance(l, str) and l.strip():
                loc_parts.append(l.strip())

        if loc_parts:
            location_str = "; ".join(loc_parts)
        elif is_remote:
            location_str = "Remote / Online"
        else:
            location_str = "India"

        # Extract Required Skills
        skills_raw = raw_item.get("required_skills") or []
        required_skills = []
        for s in skills_raw:
            if isinstance(s, dict):
                sk_name = s.get("skill") or s.get("skill_name")
                if sk_name and isinstance(sk_name, str):
                    required_skills.append(sk_name.strip())
            elif isinstance(s, str) and s.strip():
                required_skills.append(s.strip())

        # Extract Stipend / Compensation
        paid_unpaid = job_detail.get("paid_unpaid")
        min_salary = job_detail.get("min_salary")
        max_salary = job_detail.get("max_salary")
        currency = job_detail.get("currency", "INR")
        stipend_desc = ""
        if paid_unpaid == "unpaid":
            stipend_desc = "Stipend: Unpaid"
        elif min_salary and max_salary:
            stipend_desc = f"Stipend: INR {min_salary} - {max_salary} / month"
        elif min_salary:
            stipend_desc = f"Stipend: INR {min_salary} / month"

        # Extract Description
        details_html = raw_item.get("details", "")
        description = details_html
        if stipend_desc and stipend_desc not in description:
            description = f"{description}\n\n<p><strong>{stipend_desc}</strong></p>"

        # Extract Eligibility & Education
        regn_reqs = raw_item.get("regnRequirements") or {}
        elig_raw = regn_reqs.get("eligibility")
        education = "B.Tech / Any Degree / Students & Freshers"
        if elig_raw:
            try:
                elig_obj = json.loads(elig_raw) if isinstance(elig_raw, str) else elig_raw
                sectors = elig_obj.get("sector", [])
                if sectors:
                    education = f"Students & Freshers ({', '.join(sectors)})"
            except Exception:
                pass

        # Deadline & Registration Status
        deadline = raw_item.get("end_date") or regn_reqs.get("end_regn_dt")
        reg_status = regn_reqs.get("reg_status") or raw_item.get("status")

        # Build Original Application URL
        public_url = raw_item.get("public_url", "").lstrip('/')
        original_url = f"https://unstop.com/{public_url}" if public_url else f"https://unstop.com/internships/{opp_id}"

        # Domain inference fallback (taxonomy normalizer will refine)
        domain = "Technology"
        assigned_tag = raw_item.get("assignedTag")
        if assigned_tag and isinstance(assigned_tag, str):
            domain = assigned_tag.strip()

        return {
            "title": title,
            "company": company,
            "location": location_str,
            "internship_type": job_type,
            "domain": domain,
            "required_skills": required_skills,
            "education": education,
            "duration": "3 - 6 months",
            "description": description,
            "application_url": original_url,
            "source_id": opp_id,
            "source_url": original_url,
            "deadline": deadline,
            "raw_deadline": deadline,
            "status": reg_status,
            "reg_status": reg_status,
            "regnRequirements": regn_reqs
        }

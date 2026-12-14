import os
import pandas as pd
from typing import List, Dict, Any
from services.internship_ingestion.base_source import BaseSource

class ExcelSource(BaseSource):
    """
    Source Adapter for local Excel dataset file (data/interships.csv.xlsx).
    Provides seamless fallback dataset import via the unified ingestion pipeline.
    """

    def __init__(self, custom_path: str = None):
        super().__init__(source_name="EXCEL_IMPORT", source_type="excel", enabled=True)
        self.custom_path = custom_path

    def _resolve_file_path(self) -> str:
        if self.custom_path and os.path.exists(self.custom_path):
            return self.custom_path

        candidates = [
            os.path.join("data", "interships.csv.xlsx"),
            os.path.join("..", "data", "interships.csv.xlsx"),
            os.path.abspath("data/interships.csv.xlsx")
        ]
        for path in candidates:
            if os.path.exists(path):
                return path
        return None

    def fetch_raw_listings(self) -> List[Dict[str, Any]]:
        file_path = self._resolve_file_path()
        if not file_path or not os.path.exists(file_path):
            print("No internship records found in Excel source (file missing).")
            self.status = "File Not Found"
            return []

        try:
            df = pd.read_excel(file_path, engine="openpyxl")
            if len(df) == 0 or len(df.columns) < 2:
                print("No internship records found in Excel source (file empty).")
                self.status = "Empty File"
                return []

            raw_rows = []
            for idx, row in df.iterrows():
                row_dict = row.to_dict()
                row_dict["_row_idx"] = idx
                raw_rows.append(row_dict)

            self.status = "Success"
            return raw_rows
        except Exception as e:
            self.status = "Parse Error"
            self.error_message = str(e)
            print(f"[ExcelSource] Error parsing Excel file ({e}).")
            return []

    def normalize_listing(self, raw_item: Dict[str, Any]) -> Dict[str, Any]:
        normalized_row = {str(k).lower().strip(): v for k, v in raw_item.items()}

        def get_val(keys: list, default: str = ""):
            for k in keys:
                if k in normalized_row and pd.notna(normalized_row[k]):
                    return str(normalized_row[k]).strip()
            return default

        title = get_val(["title", "internship_title", "role", "position", "internship title"], "Software Intern")
        company = get_val(["company", "company_name", "organization", "company name"], "Enterprise")
        location = get_val(["location", "city", "work_location"], "Remote")
        internship_type = get_val(["internship_type", "type", "mode", "work_type"], "Full-Time")
        domain = get_val(["domain", "field", "category", "area"], "Software Engineering")
        education = get_val(["education", "qualification", "degree"], "B.Tech / B.E")
        duration = get_val(["duration", "period", "length"], "3 months")
        description = get_val(["description", "details", "about", "summary"], f"Internship position for {title} at {company}.")
        app_url = get_val(["application_url", "url", "link", "apply_link"], "")
        deadline_val = get_val(["deadline", "closing_date", "expiry_date", "end_date", "last_date", "application_deadline", "closing date"], "")
        status_val = get_val(["status", "application_status", "reg_status", "state"], "")

        # Extract raw skills list if present
        raw_skills = None
        for key in ["required_skills", "skills", "required skills", "technologies", "key_skills"]:
            if key in normalized_row and pd.notna(normalized_row[key]):
                raw_skills = normalized_row[key]
                break

        row_idx = raw_item.get("_row_idx", 0)

        return {
            "title": title,
            "company": company,
            "location": location,
            "internship_type": internship_type,
            "domain": domain,
            "required_skills": [raw_skills] if isinstance(raw_skills, str) else (raw_skills if isinstance(raw_skills, list) else []),
            "education": education,
            "duration": duration,
            "description": description,
            "application_url": app_url,
            "source_id": f"excel_row_{row_idx}_{company}_{title}".replace(" ", "_"),
            "source_url": app_url,
            "deadline": deadline_val if deadline_val else None,
            "raw_deadline": deadline_val if deadline_val else None,
            "status": status_val if status_val else None
        }

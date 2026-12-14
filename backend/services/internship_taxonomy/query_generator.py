import os
from typing import List, Optional
from .taxonomy_loader import get_taxonomy_domains

# Cycle groupings for query rotation across sync cycles
CYCLE_DOMAIN_GROUPS = [
    # Cycle 0: Tech & Data
    ["Computer Science & IT", "AI & Data Science", "Cloud & DevOps"],
    # Cycle 1: Engineering & Manufacturing
    ["Electronics & Electrical Engineering", "Mechanical Engineering", "Civil Engineering & Architecture", "Robotics & Autonomous Systems", "Automotive & Aerospace"],
    # Cycle 2: Business, Finance & Operations
    ["Business & Management", "Finance & Accounting", "Marketing & Advertising", "Sales & Customer Success", "Human Resources", "Supply Chain & Logistics"],
    # Cycle 3: Sciences, Healthcare, Creative & Emerging
    ["Biotechnology & Life Sciences", "Healthcare & Medical", "Pharmaceutical & Pharma", "Creative & Design", "Media, Content & Communication", "Environment & Sustainability", "Energy & Renewables", "Other / Emerging"]
]

def generate_adzuna_queries(cycle_index: int = 0, max_queries: Optional[int] = None) -> List[str]:
    """
    Dynamically generates controlled, prioritized, deduplicated search queries for Adzuna API
    from the active taxonomy configuration, using query rotation across sync cycles.
    """
    if max_queries is None:
        try:
            max_queries = int(os.getenv("ADZUNA_MAX_INTERNSHIP_QUERIES", "15"))
        except ValueError:
            max_queries = 15

    domains = get_taxonomy_domains()
    if not domains:
        return ["internship"]

    cycle_idx = cycle_index % len(CYCLE_DOMAIN_GROUPS)
    target_domains = CYCLE_DOMAIN_GROUPS[cycle_idx]

    queries = []
    seen = set()

    def add_query(q_str: str):
        clean_q = q_str.strip().lower()
        if clean_q and clean_q not in seen:
            seen.add(clean_q)
            queries.append(clean_q)

    # 1. Level 1 & 2: Primary target domain queries for current cycle
    for dom in domains:
        d_name = dom.get("name", "")
        if any(td.lower() in d_name.lower() for td in target_domains):
            add_query(f"{d_name} internship")
            for sub in dom.get("subdomains", []):
                for rf in sub.get("role_families", []):
                    rf_name = rf.get("name", "")
                    if rf_name:
                        add_query(f"{rf_name} internship")
                        # Add key synonyms or keywords
                        for syn in rf.get("synonyms", [])[:1]:
                            add_query(f"{syn} internship")

    # 2. Level 3 Fallback: Fill remaining query capacity from other domains
    if len(queries) < max_queries:
        for dom in domains:
            for sub in dom.get("subdomains", []):
                for rf in sub.get("role_families", []):
                    rf_name = rf.get("name", "")
                    if rf_name:
                        add_query(f"{rf_name} internship")
                    if len(queries) >= max_queries:
                        break

    # If queries exceed max_queries limit, slice to max_queries
    final_queries = queries[:max_queries]
    if not final_queries:
        final_queries = ["internship"]

    return final_queries

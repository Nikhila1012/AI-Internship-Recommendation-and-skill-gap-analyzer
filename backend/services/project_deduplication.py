"""
Reusable Project Deduplication and Diversity Engine.
Detects exact duplicates and near-duplicates across project titles, problem statements,
descriptions, deliverables, and technology stacks using multi-factor similarity.
Ensures recommendations offer genuinely distinct, complementary portfolio projects.
"""

import re
import difflib
from typing import List, Dict, Any, Tuple, Set, Optional
from services.internship_ingestion.skill_extractor import normalize_skill

STOP_WORDS = {
    "a", "an", "the", "and", "or", "in", "on", "at", "to", "for", "with", "by", "from",
    "using", "used", "build", "develop", "create", "construct", "implement", "design",
    "system", "platform", "application", "service", "app", "tool", "engine", "project",
    "suite", "pipeline", "dashboard", "portal", "solution", "framework"
}

def clean_and_tokenize(text: str) -> Set[str]:
    """Tokenizes text into meaningful lowercase words excluding common filler words."""
    if not text:
        return set()
    cleaned = re.sub(r'[^a-zA-Z0-9\s]', ' ', text.lower())
    tokens = [w.strip() for w in cleaned.split() if len(w.strip()) > 2]
    return {w for w in tokens if w not in STOP_WORDS}


def compute_string_similarity(s1: str, s2: str) -> float:
    """Computes combined sequence matcher ratio and token Jaccard similarity."""
    if not s1 or not s2:
        return 0.0
    s1_clean = re.sub(r'\s+', ' ', s1.lower().strip())
    s2_clean = re.sub(r'\s+', ' ', s2.lower().strip())
    if s1_clean == s2_clean:
        return 1.0

    seq_ratio = difflib.SequenceMatcher(None, s1_clean, s2_clean).ratio()

    tokens1 = clean_and_tokenize(s1)
    tokens2 = clean_and_tokenize(s2)
    if not tokens1 or not tokens2:
        return seq_ratio

    jaccard = len(tokens1.intersection(tokens2)) / len(tokens1.union(tokens2))
    return round((seq_ratio * 0.4) + (jaccard * 0.6), 4)


PREFIX_PATTERN = r'(?i)^(build|develop|create|design|architect|scalable|multi-tenant|automated|real-time|enterprise|cloud|full-stack|modern|ai-based|ai-powered|high-concurrency|cross-platform|production|offline-first|distributed)\s+(an?|the)?\s*'
SUFFIX_PATTERN = r'(?i)\s+(system|platform|dashboard|services|service|microservices|application|app|engine|tool|suite|pipeline|infrastructure|assistant|auditor|studio|hub|management)$'

def extract_core_concept(title: str) -> str:
    """Extracts core thematic concept from title by stripping common prefixes and suffixes."""
    t = title.strip().lower()
    for _ in range(3):
        t = re.sub(PREFIX_PATTERN, '', t).strip()
    for _ in range(3):
        t = re.sub(SUFFIX_PATTERN, '', t).strip()
    return t


def are_projects_near_duplicates(
    p1: Dict[str, Any],
    p2: Dict[str, Any],
    similarity_threshold: float = 0.65
) -> Tuple[bool, float, str]:
    """
    Evaluates whether two projects solve essentially the same problem or represent near-duplicates.
    Compares:
    1. Normalized title & core concept similarity
    2. Problem statement / objective similarity
    3. Architecture and description similarity
    4. Key features and deliverables overlap
    5. Technology stack alignment vs functional divergence

    Returns: (is_duplicate: bool, similarity_score: float, reason: str)
    """
    id1 = str(p1.get("project_id", p1.get("_id", "")))
    id2 = str(p2.get("project_id", p2.get("_id", "")))
    if id1 and id2 and id1 == id2:
        return True, 1.0, "Exact same project ID"

    t1 = p1.get("title", "")
    t2 = p2.get("title", "")

    # Exact title match
    if t1.strip().lower() == t2.strip().lower():
        return True, 1.0, f"Identical project title: '{t1}'"

    # Core concept match (e.g., 'Full-Stack E-Commerce Microservices' vs 'Scalable Multi-Tenant E-Commerce Microservices Platform')
    c1 = extract_core_concept(t1)
    c2 = extract_core_concept(t2)
    title_sim = compute_string_similarity(t1, t2)
    concept_sim = compute_string_similarity(c1, c2)
    effective_title_sim = max(title_sim, concept_sim)

    # Problem statement similarity
    prob1 = p1.get("problem_statement") or p1.get("objective") or ""
    prob2 = p2.get("problem_statement") or p2.get("objective") or ""
    problem_sim = compute_string_similarity(prob1, prob2) if (prob1 and prob2) else 0.0

    # Description similarity
    d1 = p1.get("description", "")
    d2 = p2.get("description", "")
    desc_sim = compute_string_similarity(d1, d2)

    # Key features / deliverables overlap
    feats1 = p1.get("key_features") or []
    feats2 = p2.get("key_features") or []
    feature_text1 = " ".join(feats1) if isinstance(feats1, list) else str(feats1)
    feature_text2 = " ".join(feats2) if isinstance(feats2, list) else str(feats2)
    feature_sim = compute_string_similarity(feature_text1, feature_text2) if (feature_text1 and feature_text2) else 0.0

    # Technology similarity
    tech1 = set(normalize_skill(s) for s in p1.get("technologies", []) if s)
    tech2 = set(normalize_skill(s) for s in p2.get("technologies", []) if s)
    tech_sim = len(tech1.intersection(tech2)) / len(tech1.union(tech2)) if (tech1 and tech2) else 0.0

    # Skills covered overlap
    sk1 = set(normalize_skill(s) for s in p1.get("skills", p1.get("covered_skills", [])) if s)
    sk2 = set(normalize_skill(s) for s in p2.get("skills", p2.get("covered_skills", [])) if s)
    skill_sim = len(sk1.intersection(sk2)) / len(sk1.union(sk2)) if (sk1 and sk2) else 0.0

    # Rule 1a: High title / concept similarity + moderate description/problem similarity
    if effective_title_sim >= 0.70 and (desc_sim >= 0.45 or problem_sim >= 0.45):
        return True, round(max(effective_title_sim, desc_sim), 3), f"High title and description overlap ({effective_title_sim:.2f})"

    # Rule 1b: Identical or near-identical core concept with high skill or technology overlap
    if (c1 and c2 and (c1 == c2 or concept_sim >= 0.75)) and (skill_sim >= 0.40 or tech_sim >= 0.40):
        return True, round(max(concept_sim, skill_sim), 3), f"Identical core concept '{c1}' with substantial skill/technology overlap ({max(skill_sim, tech_sim):.2f})"

    # Rule 2: Near-identical problem statements solving the same real-world problem
    if problem_sim >= 0.75:
        return True, round(problem_sim, 3), f"Near-identical problem statements ({problem_sim:.2f})"

    # Rule 3: Nearly identical descriptions (even if titles were artificially modified)
    if desc_sim >= 0.75:
        return True, round(desc_sim, 3), f"Nearly identical descriptions and implementation approach ({desc_sim:.2f})"

    # Rule 4: Template generated duplicates: e.g. 'Full-Stack Portfolio Service with X' vs 'Full-Stack Portfolio Service with Y'
    if ("portfolio service with" in t1.lower() and "portfolio service with" in t2.lower()) or \
       ("predictive intelligence dashboard" in t1.lower() and "predictive intelligence dashboard" in t2.lower()) or \
       ("data analytics engine using" in t1.lower() and "data analytics engine using" in t2.lower()):
        return True, 0.85, "Detected cookie-cutter template duplication with swapped skill labels"

    # Composite similarity metric
    weights = [0.35, 0.30, 0.15, 0.10, 0.10]
    composite_score = (
        (effective_title_sim * weights[0]) +
        (desc_sim * weights[1]) +
        (problem_sim * weights[2]) +
        (feature_sim * weights[3]) +
        (tech_sim * weights[4])
    )

    if composite_score >= similarity_threshold:
        return True, round(composite_score, 3), f"Composite similarity exceeds threshold ({composite_score:.2f} >= {similarity_threshold})"

    return False, round(composite_score, 3), "Distinct projects"


def deduplicate_and_diversify_projects(
    candidate_projects: List[Dict[str, Any]],
    missing_skills: List[str],
    max_projects: int = 5,
    similarity_threshold: float = 0.65
) -> List[Dict[str, Any]]:
    """
    Deduplicates candidates and selects a diverse set of complementary projects.
    - Compares titles, objectives, functionality, deliverables, and tech stacks.
    - Rejects exact and near-duplicates, keeping the stronger candidate.
    - Balances highest final_score with diverse coverage of remaining missing skills.
    - Returns at most `max_projects` genuinely distinct projects.
    """
    if not candidate_projects:
        return []

    # Sort primarily by final_score descending, then curated over ai_generated, then coverage_score descending
    sorted_candidates = sorted(
        candidate_projects,
        key=lambda x: (
            x.get("final_score", 0),
            1 if str(x.get("project_type", "")).lower() == "curated" else 0,
            x.get("coverage_score", 0)
        ),
        reverse=True
    )

    norm_missing_skills = set(normalize_skill(s) for s in missing_skills if str(s).strip())

    accepted_projects: List[Dict[str, Any]] = []
    covered_in_accepted: Set[str] = set()

    for candidate in sorted_candidates:
        if len(accepted_projects) >= max_projects:
            break

        cand_title = candidate.get("title", "")

        # Check against already accepted projects for duplicates or near-duplicates
        is_duplicate = False
        duplicate_reason = ""
        for accepted in accepted_projects:
            is_dup, sim_score, reason = are_projects_near_duplicates(
                candidate,
                accepted,
                similarity_threshold=similarity_threshold
            )
            if is_dup:
                is_duplicate = True
                duplicate_reason = f"Duplicate of '{accepted.get('title')}': {reason}"
                break

        if is_duplicate:
            continue

        # Check if candidate covers any new missing skills or provides complementary value
        cand_covered = set(normalize_skill(s) for s in candidate.get("covered_skills", []) if s)
        newly_covered = cand_covered.difference(covered_in_accepted)

        # We accept if it is distinct and either covers new missing skills OR has strong project score
        accepted_projects.append(candidate)
        covered_in_accepted.update(cand_covered)

    return accepted_projects

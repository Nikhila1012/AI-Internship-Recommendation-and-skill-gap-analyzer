"""
Internship Taxonomy Package.
Provides hierarchical classification, dynamic Adzuna discovery query generation,
role normalization, and taxonomy management.
"""

from .taxonomy_loader import get_taxonomy, get_taxonomy_version
from .taxonomy_classifier import classify_internship_taxonomy
from .query_generator import generate_adzuna_queries
from .role_normalizer import normalize_role_name
from .domain_matcher import (
    get_selectable_domain_options,
    resolve_domain_node,
    evaluate_internship_domain_relevance
)

__all__ = [
    "get_taxonomy",
    "get_taxonomy_version",
    "classify_internship_taxonomy",
    "generate_adzuna_queries",
    "normalize_role_name",
    "get_selectable_domain_options",
    "resolve_domain_node",
    "evaluate_internship_domain_relevance"
]


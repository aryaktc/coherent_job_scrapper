"""
PostgreSQL helpers for ``skills`` stored as JSON/JSONB.

Cast to JSONB before ``jsonb_*`` functions and ``@>`` containment so queries
work whether the column was created as ``json`` or ``jsonb``.
"""

from __future__ import annotations

from sqlalchemy import cast, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import ColumnElement


def skills_as_jsonb(skills_column: ColumnElement) -> ColumnElement:
    """Cast the ORM ``skills`` column to PostgreSQL JSONB."""
    return cast(skills_column, JSONB)


def jsonb_skills_array_elements(skills_column: ColumnElement):
    """``jsonb_array_elements_text(skills::jsonb)`` as a SQL expression."""
    return func.jsonb_array_elements_text(skills_as_jsonb(skills_column))


def skills_contains_skill(skills_column: ColumnElement, skill: str) -> ColumnElement:
    """JSONB containment: skills @> '["skill"]'::jsonb (skill lowercased)."""
    s = skill.strip().lower()
    return skills_as_jsonb(skills_column).contains([s])

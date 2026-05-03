"""Core package initialization."""

from findflow.core.matcher import (
    BaseMatcher,
    FuzzyMatcher,
    RegexMatcher,
    ExactMatcher,
    SmartMatcher,
    MatcherFactory,
    MatchResult,
)

__all__ = [
    "BaseMatcher",
    "FuzzyMatcher",
    "RegexMatcher",
    "ExactMatcher",
    "SmartMatcher",
    "MatcherFactory",
    "MatchResult",
]

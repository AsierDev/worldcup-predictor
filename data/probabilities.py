"""Probability constants and derivation functions for match simulation."""

import hashlib

# ── Constants ──────────────────────────────────────────────────────────────
HOME_ADVANTAGE = 1.1
UPSET_CHANCE = 0.07
STRENGTH_EXPONENT = 0.24
UPSET_FAVORITE_FACTOR = 0.6
UPSET_UNDERDOG_FACTOR = 1.8
EXTRA_TIME_FACTOR = 0.4
PENALTY_BASE = 0.5
PENALTY_STRENGTH_COEFF = 0.03
PENALTY_MIN = 0.35
PENALTY_MAX = 0.65

def _deterministic_hash(s: str) -> int:
    """Deterministic hash of a string, consistent across Python processes."""
    return int(hashlib.md5(s.encode()).hexdigest(), 16)


def compute_win_probability(fifa_ranking: int, explicit_prob: float | None) -> float:
    """Return explicit probability if given, otherwise derive from FIFA ranking.

    Formula for derived probability:
        prob = (101 - fifa_ranking) / 5050 * 0.09
    """
    if explicit_prob is not None:
        return explicit_prob
    return (101 - fifa_ranking) / 5050 * 0.09


def compute_team_strength(win_prob: float, fifa_ranking: int) -> float:
    """Compute team strength from win probability.
    
    Uses a power transformation of win probability to determine strength.
    The FIFA ranking parameter is accepted for API compatibility but not used,
    as betting odds already incorporate all relevant information including rankings.
    
    Formula:
        strength = (win_prob * 100) ** STRENGTH_EXPONENT
    """
    return (win_prob * 100) ** STRENGTH_EXPONENT


def derive_attack_strength(strength: float, team_name: str) -> float:
    """Derive attack strength from team strength and name hash.

    Formula:
        attack = strength * (0.97 + hash(team_name) % 7 / 100)

    Hash variation is ±3% (range 0.97–1.03) to reduce systematic bias.
    """
    return strength * (0.97 + _deterministic_hash(team_name) % 7 / 100)


def derive_defense_strength(strength: float, team_name: str) -> float:
    """
    Derive opponent's defensive vulnerability from team strength.
    Uses a compressed formula: 2.5 / (strength + 1.5) with per-team variation.

    Hash variation is ±3% (range 0.97–1.03) to reduce systematic bias.

    - Strong teams (strength ~1.6): defense ≈ 0.80 (hard to score against)
    - Weak teams (strength ~0.3): defense ≈ 1.37 (easier to score against)

    This produces λ values in [0.2, 3.0] range for realistic football scores.
    """
    factor = 0.97 + _deterministic_hash(team_name[::-1]) % 7 / 100
    base_defense = 2.5 / (strength + 1.5)
    return base_defense * factor

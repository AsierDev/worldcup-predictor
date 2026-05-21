"""Poisson-based match simulation engine for 2026 FIFA World Cup."""

from dataclasses import dataclass, field
from typing import Optional
import numpy as np

from data.teams import Team
from data.probabilities import (
    HOME_ADVANTAGE,
    UPSET_CHANCE,
    UPSET_FAVORITE_FACTOR,
    UPSET_UNDERDOG_FACTOR,
    EXTRA_TIME_FACTOR,
    PENALTY_BASE,
    PENALTY_STRENGTH_COEFF,
    PENALTY_MIN,
    PENALTY_MAX,
)

@dataclass
class MatchResult:
    """Result of a simulated match."""
    team_a: Team
    team_b: Team
    score_a: int
    score_b: int
    extra_time: bool = False
    penalty_shootout: bool = False
    penalty_score_a: Optional[int] = None
    penalty_score_b: Optional[int] = None
    winner: Optional[Team] = None  # None for group stage draws
    match_number: Optional[int] = None
    group: Optional[str] = None
    round_name: Optional[str] = None
    had_upset: bool = False  # Track if upset mechanism triggered

def simulate_match(
    team_a: Team,
    team_b: Team,
    seed: Optional[int] = None,
    is_knockout: bool = False,
    home_team: Optional[Team] = None,
    match_number: Optional[int] = None,
    group: Optional[str] = None,
    round_name: Optional[str] = None,
) -> MatchResult:
    """
    Simulate a single match between two teams.

    Args:
        team_a: First team
        team_b: Second team
        seed: Random seed for reproducibility. If None, uses system entropy.
        is_knockout: If True, match must produce a winner (extra time + penalties)
        home_team: Which team gets home advantage (None = no home advantage).
                   Must be either team_a or team_b, or None.
        match_number: Official match number (1-104)
        group: Group letter (None for knockout)
        round_name: Round name (e.g., "Group Stage", "Round of 32")

    Returns:
        MatchResult with scores, winner, and metadata.
    """
    rng = np.random.default_rng(seed)

    # Calculate expected goals: attack * opponent's defensive vulnerability
    lambda_a = team_a.attack * team_b.defense
    lambda_b = team_b.attack * team_a.defense

    # Apply home advantage (group stage only per spec)
    if home_team is team_a:
        lambda_a *= HOME_ADVANTAGE  # 1.1
    elif home_team is team_b:
        lambda_b *= HOME_ADVANTAGE  # 1.1

    # --- UPSET MECHANISM (7% chance) ---
    had_upset = False
    if rng.random() < UPSET_CHANCE:
        had_upset = True
        if team_a.win_probability > team_b.win_probability:
            # Team A is favorite, Team B is underdog
            lambda_a *= UPSET_FAVORITE_FACTOR  # 0.6
            lambda_b *= UPSET_UNDERDOG_FACTOR  # 1.8
        else:
            # Team B is favorite, Team A is underdog
            lambda_b *= UPSET_FAVORITE_FACTOR  # 0.6
            lambda_a *= UPSET_UNDERDOG_FACTOR  # 1.8

    # Cap extreme values: no team should be expected to score >4.0 goals
    # This prevents unrealistic blowouts while keeping competitive matches intact
    lambda_a = max(0.1, min(4.0, lambda_a))
    lambda_b = max(0.1, min(4.0, lambda_b))

    # Sample goals from Poisson
    score_a = rng.poisson(lambda_a)
    score_b = rng.poisson(lambda_b)

    extra_time = False
    penalty_shootout = False
    penalty_score_a = None
    penalty_score_b = None

    # Extra time (knockout only, if tied after 90 min)
    if is_knockout and score_a == score_b:
        extra_time = True
        lambda_a_et = lambda_a * EXTRA_TIME_FACTOR  # 0.4
        lambda_b_et = lambda_b * EXTRA_TIME_FACTOR  # 0.4
        et_score_a = rng.poisson(lambda_a_et)
        et_score_b = rng.poisson(lambda_b_et)
        score_a += et_score_a
        score_b += et_score_b

    pen_winner = None
    # Penalty shootout (knockout only, if still tied after ET)
    if is_knockout and score_a == score_b:
        penalty_shootout = True
        penalty_result = simulate_penalty_shootout(team_a, team_b, rng)
        penalty_score_a, penalty_score_b, pen_winner = penalty_result

    # Determine winner
    winner = None
    if penalty_shootout and pen_winner is not None:
        winner = pen_winner
    elif is_knockout or score_a != score_b:
        winner = team_a if score_a > score_b else team_b

    return MatchResult(
        team_a=team_a,
        team_b=team_b,
        score_a=score_a,
        score_b=score_b,
        extra_time=extra_time,
        penalty_shootout=penalty_shootout,
        penalty_score_a=penalty_score_a,
        penalty_score_b=penalty_score_b,
        winner=winner,
        match_number=match_number,
        group=group,
        round_name=round_name,
        had_upset=had_upset,
    )

def simulate_penalty_shootout(
    team_a: Team,
    team_b: Team,
    rng: np.random.Generator,
) -> tuple[int, int, Team]:
    """
    Simulate a penalty shootout using binomial distribution.
    
    Each team takes 5 mandatory penalties. If tied, sudden death rounds.
    Per-kick scoring probability is ~75% with slight strength bias.
    
    Returns:
        (penalty_score_a, penalty_score_b, winner)
    """
    # Per-kick scoring probability (real-world ~75% conversion)
    base_score_prob = 0.75
    # Slight bias based on team strength difference
    strength_bias = (team_a.strength - team_b.strength) * 0.015
    prob_a = max(0.55, min(0.90, base_score_prob + strength_bias))
    prob_b = max(0.55, min(0.90, base_score_prob - strength_bias))
    
    # 5 mandatory rounds
    score_a = int(rng.binomial(5, prob_a))
    score_b = int(rng.binomial(5, prob_b))
    
    # Sudden death if tied
    round_num = 6
    while score_a == score_b:
        score_a += int(rng.binomial(1, prob_a))
        score_b += int(rng.binomial(1, prob_b))
        round_num += 1
        if round_num > 30:  # Safety limit for extremely rare cases
            # Break tie via random draw
            if rng.random() < 0.5:
                score_a += 1
            else:
                score_b += 1
            break
    
    winner = team_a if score_a > score_b else team_b
    return (score_a, score_b, winner)

def derive_seed(global_seed: Optional[int], match_index: int) -> Optional[int]:
    """
    Derive a per-match seed from a global seed and match index.
    Ensures deterministic but different results for each match.
    """
    if global_seed is None:
        return None
    return global_seed * 10000 + match_index

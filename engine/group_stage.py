"""Group stage simulation engine for 2026 FIFA World Cup."""

from dataclasses import dataclass
from typing import Optional

import numpy as np

from data.teams import Team, GROUPS
from engine.match import simulate_match, MatchResult, derive_seed


@dataclass
class GroupStanding:
    """Standing record for a team in a group."""
    team: Team
    group: str
    played: int = 0
    won: int = 0
    drawn: int = 0
    lost: int = 0
    goals_for: int = 0
    goals_against: int = 0
    points: int = 0

    @property
    def goal_difference(self) -> int:
        return self.goals_for - self.goals_against


@dataclass
class GroupStageResult:
    """Complete group stage results."""
    standings: dict[str, list[GroupStanding]]  # group letter -> sorted standings
    matches: list[MatchResult]  # all 72 group matches
    third_place_qualifiers: list[tuple[str, GroupStanding]]  # (group_letter, standing)
    third_place_groups: set[str]  # set of group letters whose 3rd place advanced


def simulate_group_stage(
    seed: Optional[int] = None,
    groups: dict[str, list[Team]] = None,
) -> GroupStageResult:
    """
    Simulate the full group stage for all 12 groups.

    Args:
        seed: Global seed for reproducibility
        groups: Optional override of groups (defaults to GROUPS from data.teams)

    Returns:
        GroupStageResult with standings, matches, and third-place info.
    """
    if groups is None:
        groups = GROUPS

    all_matches = []
    all_standings = {}
    match_counter = 1

    for group_letter in sorted(groups.keys()):
        teams = groups[group_letter]
        t1, t2, t3, t4 = teams[0], teams[1], teams[2], teams[3]

        # Matchday 1: t1 vs t2, t3 vs t4
        # Matchday 2: t1 vs t3, t2 vs t4
        # Matchday 3: t1 vs t4, t2 vs t3
        matchups = [
            (t1, t2), (t3, t4),  # MD1
            (t1, t3), (t2, t4),  # MD2
            (t1, t4), (t2, t3),  # MD3
        ]

        group_matches = []
        for home, away in matchups:
            match_seed = derive_seed(seed, match_counter)
            result = simulate_match(
                home, away,
                seed=match_seed,
                is_knockout=False,
                home_team=home if home.name in ("USA", "Mexico", "Canada") else None,
                match_number=match_counter,
                group=group_letter,
                round_name="Group Stage",
            )
            group_matches.append(result)
            match_counter += 1

        all_matches.extend(group_matches)

        # Compute standings for this group
        standings = compute_group_standings(teams, group_matches, group_letter, seed=seed)
        all_standings[group_letter] = standings

    # Determine third-place qualifiers
    third_place_qualifiers, third_place_groups = determine_third_place_qualifiers(all_standings)

    return GroupStageResult(
        standings=all_standings,
        matches=all_matches,
        third_place_qualifiers=third_place_qualifiers,
        third_place_groups=third_place_groups,
    )


def compute_group_standings(
    teams: list[Team],
    matches: list[MatchResult],
    group_letter: str,
    seed: Optional[int] = None,
) -> list[GroupStanding]:
    """Compute standings for a single group from match results."""
    standings = {team.name: GroupStanding(team=team, group=group_letter) for team in teams}

    for match in matches:
        a = standings[match.team_a.name]
        b = standings[match.team_b.name]

        a.played += 1
        b.played += 1
        a.goals_for += match.score_a
        a.goals_against += match.score_b
        b.goals_for += match.score_b
        b.goals_against += match.score_a

        if match.winner is None:  # Draw
            a.drawn += 1
            b.drawn += 1
            a.points += 1
            b.points += 1
        elif match.winner.name == match.team_a.name:
            a.won += 1
            b.lost += 1
            a.points += 3
        else:
            b.won += 1
            a.lost += 1
            b.points += 3

    # Sort by tiebreakers
    group_seed = derive_seed(seed, hash(group_letter) % 10000) if seed is not None else None
    return rank_group(list(standings.values()), matches, group_seed)


def rank_group(
    standings: list[GroupStanding],
    group_matches: list[MatchResult],
    seed: Optional[int] = None,
) -> list[GroupStanding]:
    """
    Rank teams within a group using FIFA 2026 tiebreakers.

    Tiebreaker order (FIFA 2026):
    1. Points
    2. Head-to-head points (among tied teams)
    3. Head-to-head goal difference
    4. Head-to-head goals scored
    5. Overall goal difference
    6. Overall goals scored
    7. FIFA ranking (lower = better)
    8. Random draw (using seeded RNG)
    """
    rng = np.random.default_rng(seed) if seed is not None else np.random.default_rng()
    return rank_group_fifa_2026(standings, group_matches, rng)


def rank_group_fifa_2026(
    standings: list[GroupStanding],
    group_matches: list[MatchResult],
    rng: np.random.Generator,
) -> list[GroupStanding]:
    """
    Rank teams using exact FIFA 2026 tiebreaker order:
    1. Points
    2. Head-to-head points (among all tied teams)
    3. Head-to-head goal difference
    4. Head-to-head goals scored
    5. Overall goal difference
    6. Overall goals scored
    7. FIFA ranking
    8. Random draw
    """
    if len(standings) <= 1:
        return standings

    # Sort by points first
    standings.sort(key=lambda s: -s.points)

    # Find groups of teams tied on points
    result = []
    i = 0
    while i < len(standings):
        # Find all teams with same points
        j = i
        while j < len(standings) and standings[j].points == standings[i].points:
            j += 1

        tied = standings[i:j]

        if len(tied) == 1:
            result.append(tied[0])
        else:
            # Apply tiebreakers to the tied group
            resolved = resolve_tied_group(tied, group_matches, rng)
            result.extend(resolved)

        i = j

    return result


def resolve_tied_group(
    tied: list[GroupStanding],
    group_matches: list[MatchResult],
    rng: np.random.Generator,
) -> list[GroupStanding]:
    """Resolve a group of teams tied on points using head-to-head criteria."""

    # Get head-to-head matches among tied teams
    h2h_matches = []
    for match in group_matches:
        a_name = match.team_a.name
        b_name = match.team_b.name
        a_in_tied = any(t.team.name == a_name for t in tied)
        b_in_tied = any(t.team.name == b_name for t in tied)
        if a_in_tied and b_in_tied:
            h2h_matches.append(match)

    # Compute head-to-head stats for tied teams
    h2h = {}
    for t in tied:
        h2h[t.team.name] = {'pts': 0, 'gf': 0, 'ga': 0}

    for match in h2h_matches:
        a_name = match.team_a.name
        b_name = match.team_b.name
        if a_name not in h2h or b_name not in h2h:
            continue
        h2h[a_name]['gf'] += match.score_a
        h2h[a_name]['ga'] += match.score_b
        h2h[b_name]['gf'] += match.score_b
        h2h[b_name]['ga'] += match.score_a
        if match.winner is None:
            h2h[a_name]['pts'] += 1
            h2h[b_name]['pts'] += 1
        elif match.winner.name == a_name:
            h2h[a_name]['pts'] += 3
        else:
            h2h[b_name]['pts'] += 3

    # Sort by head-to-head criteria
    def h2h_key(s: GroupStanding):
        stats = h2h[s.team.name]
        return (
            -stats['pts'],
            -(stats['gf'] - stats['ga']),
            -stats['gf'],
            -s.goal_difference,
            -s.goals_for,
            s.team.fifa_ranking,
        )

    tied.sort(key=h2h_key)

    # Check if still tied after H2H
    # If top of remaining tied group is tied with next, check sub-ties
    i = 0
    result = []
    while i < len(tied):
        j = i
        while j < len(tied) and h2h_key(tied[j]) == h2h_key(tied[i]):
            j += 1

        sub_tied = tied[i:j]
        if len(sub_tied) == 1:
            result.append(sub_tied[0])
        else:
            # Still tied — use FIFA ranking then random draw
            sub_tied.sort(key=lambda s: s.team.fifa_ranking)
            # If STILL tied (same ranking), random shuffle
            if len(sub_tied) > 1 and sub_tied[0].team.fifa_ranking == sub_tied[-1].team.fifa_ranking:
                indices = list(range(len(sub_tied)))
                rng.shuffle(indices)
                sub_tied = [sub_tied[idx] for idx in indices]
            result.extend(sub_tied)

        i = j

    return result


def determine_third_place_qualifiers(
    all_standings: dict[str, list[GroupStanding]],
) -> tuple[list[tuple[str, GroupStanding]], set[str]]:
    """
    Determine which 8 third-placed teams advance.

    All 12 third-placed teams are ranked by:
    1. Points
    2. Goal difference
    3. Goals scored
    4. FIFA ranking

    Returns:
        Sorted list of (group_letter, standing) for the 8 qualifiers,
        and set of qualifying group letters.
    """
    third_places = []
    for group_letter, standings in all_standings.items():
        third = standings[2]  # 0-indexed: position 3
        third_places.append((group_letter, third))

    # Sort by qualification criteria
    def sort_key(item: tuple[str, GroupStanding]):
        _, standing = item
        return (
            -standing.points,
            -standing.goal_difference,
            -standing.goals_for,
            standing.team.fifa_ranking,
        )

    third_places.sort(key=sort_key)

    # Top 8 qualify
    qualifiers = third_places[:8]
    qualifying_groups = {group for group, _ in qualifiers}

    return qualifiers, qualifying_groups

def get_qualifying_third_place_groups(
    all_standings: dict[str, list[GroupStanding]],
) -> set[str]:
    """
    Return the set of group letters whose third-placed team qualified.
    """
    _, qualifying_groups = determine_third_place_qualifiers(all_standings)
    return qualifying_groups

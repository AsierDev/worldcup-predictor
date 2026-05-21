"""Knockout stage simulation engine for the 2026 FIFA World Cup.

Handles the full knockout bracket from Round of 32 through the Final,
including third-place match. Uses the 495-combination bracket table
to determine third-place team matchups.
"""

from dataclasses import dataclass
from typing import Optional

from data.teams import Team
from data.bracket_table import get_third_place_matchups
from engine.group_stage import (
    GroupStageResult,
    GroupStanding,
    simulate_group_stage,
)
from engine.match import MatchResult, derive_seed, simulate_match

PHASE_ORDER = [
    "Group Exit",
    "Round of 32",
    "Round of 16",
    "Quarterfinals",
    "Semifinals",
    "Final",
    "Champion",
]



@dataclass
class KnockoutResult:
    """Complete knockout stage results."""
    round_of_32: list[MatchResult]
    round_of_16: list[MatchResult]
    quarterfinals: list[MatchResult]
    semifinals: list[MatchResult]
    third_place: MatchResult
    final: MatchResult
    champion: Team


@dataclass
class TournamentResult:
    """Complete tournament results from group stage through final."""
    group_standings: dict[str, list[GroupStanding]]
    group_matches: list[MatchResult]
    third_place_qualifiers: list[tuple[str, GroupStanding]]
    third_place_groups: set[str]
    knockout_result: KnockoutResult
    champion: Team


def construct_round_of_32(
    group_standings: dict[str, list[GroupStanding]],
    third_place_groups: set[str],
) -> list[tuple[Team, Team, int]]:
    """Build the 32-team bracket.

    Returns list of (team_a, team_b, match_number) for all 16 R32 matches.
    """
    # Get third-place assignments from bracket table
    matchups = get_third_place_matchups(third_place_groups)

    # Helper: get team by position in group
    def get_team(group_letter: str, position: int) -> Team:
        standings = group_standings[group_letter]
        return standings[position - 1].team

    matches: list[tuple[Team, Team, int]] = []

    # Fixed matchups (group winner vs runner-up, or runner-up vs runner-up)
    FIXED = [
        (73, ("2A", "2B")),
        (75, ("1F", "2C")),
        (76, ("1C", "2F")),
        (78, ("2E", "2I")),
        (83, ("2K", "2L")),
        (84, ("1H", "2J")),
        (86, ("1J", "2H")),
        (88, ("2D", "2G")),
    ]
    for match_num, (spec_a, spec_b) in FIXED:
        pos_a, grp_a = int(spec_a[0]), spec_a[1]
        pos_b, grp_b = int(spec_b[0]), spec_b[1]
        team_a = get_team(grp_a, pos_a)
        team_b = get_team(grp_b, pos_b)
        matches.append((team_a, team_b, match_num))

    # Third-place matchups (group winner vs third-placed team)
    THIRD_SLOTS = {
        74: "1E",
        77: "1I",
        79: "1A",
        80: "1L",
        81: "1D",
        82: "1G",
        85: "1B",
        87: "1K",
    }
    for match_num, slot in sorted(THIRD_SLOTS.items()):
        winner_spec = matchups.get(slot, "")
        if winner_spec and len(winner_spec) >= 2:
            third_group = winner_spec[1]  # Extract group letter from '3X'
            team_a = get_team(slot[1], 1)  # Group winner (e.g., group E for '1E')
            team_b = group_standings[third_group][2].team  # Third-placed team
            matches.append((team_a, team_b, match_num))

    # Sort by match number
    matches.sort(key=lambda x: x[2])
    return matches


def simulate_knockout_round(
    matches: list[tuple[Team, Team, int]],
    seed: Optional[int] = None,
    round_name: str = "",
) -> list[MatchResult]:
    """Simulate a knockout round. All matches must produce a winner."""
    results = []
    for team_a, team_b, match_num in matches:
        match_seed = derive_seed(seed, match_num)
        result = simulate_match(
            team_a,
            team_b,
            seed=match_seed,
            is_knockout=True,
            home_team=None,
            match_number=match_num,
            round_name=round_name,
        )
        results.append(result)
    return results


def simulate_knockout(
    round_of_32_matches: list[tuple[Team, Team, int]],
    seed: Optional[int] = None,
) -> KnockoutResult:
    """Run the full knockout stage from R32 to Final."""
    # Round of 32
    r32 = simulate_knockout_round(round_of_32_matches, seed, "Round of 32")
    r32_by_num = {r.match_number: r for r in r32}

    # Round of 16: winners feed according to bracket
    R32_TO_R16 = [
        (89, [73, 75]),
        (90, [74, 77]),
        (91, [76, 78]),
        (92, [79, 80]),
        (93, [83, 84]),
        (94, [81, 82]),
        (95, [86, 88]),
        (96, [85, 87]),
    ]

    r16_matches: list[tuple[Team, Team, int]] = []
    for match_num, (src_a, src_b) in R32_TO_R16:
        team_a = r32_by_num[src_a].winner
        team_b = r32_by_num[src_b].winner
        r16_matches.append((team_a, team_b, match_num))

    r16 = simulate_knockout_round(r16_matches, seed, "Round of 16")
    r16_by_num = {r.match_number: r for r in r16}

    # Quarterfinals
    R16_TO_QF = [
        (97, [89, 90]),
        (98, [93, 94]),
        (99, [91, 92]),
        (100, [95, 96]),
    ]

    qf_matches: list[tuple[Team, Team, int]] = []
    for match_num, (src_a, src_b) in R16_TO_QF:
        team_a = r16_by_num[src_a].winner
        team_b = r16_by_num[src_b].winner
        qf_matches.append((team_a, team_b, match_num))

    qf = simulate_knockout_round(qf_matches, seed, "Quarterfinals")
    qf_by_num = {r.match_number: r for r in qf}

    # Semifinals
    SF = [
        (101, [97, 98]),
        (102, [99, 100]),
    ]

    sf_matches: list[tuple[Team, Team, int]] = []
    for match_num, (src_a, src_b) in SF:
        team_a = qf_by_num[src_a].winner
        team_b = qf_by_num[src_b].winner
        sf_matches.append((team_a, team_b, match_num))

    sf = simulate_knockout_round(sf_matches, seed, "Semifinals")
    sf_by_num = {r.match_number: r for r in sf}

    # Third place: losers of semifinals
    def get_loser(result: MatchResult) -> Team:
        if result.winner.name == result.team_a.name:
            return result.team_b
        return result.team_a

    sf_loser_1 = get_loser(sf_by_num[101])
    sf_loser_2 = get_loser(sf_by_num[102])

    third_place = simulate_match(
        sf_loser_1,
        sf_loser_2,
        seed=derive_seed(seed, 103),
        is_knockout=True,
        home_team=None,
        match_number=103,
        round_name="Third Place",
    )

    # Final
    final_match = simulate_match(
        sf_by_num[101].winner,
        sf_by_num[102].winner,
        seed=derive_seed(seed, 104),
        is_knockout=True,
        home_team=None,
        match_number=104,
        round_name="Final",
    )

    return KnockoutResult(
        round_of_32=r32,
        round_of_16=r16,
        quarterfinals=qf,
        semifinals=sf,
        third_place=third_place,
        final=final_match,
        champion=final_match.winner,
    )


def simulate_full_tournament(
    seed: Optional[int] = None,
    groups: dict[str, list[Team]] = None,
) -> TournamentResult:
    """Simulate a complete World Cup from group stage through final."""
    # Group stage
    group_result = simulate_group_stage(seed=seed, groups=groups)

    # Round of 32 construction
    r32 = construct_round_of_32(
        group_result.standings,
        group_result.third_place_groups,
    )

    # Knockout stage
    knockout = simulate_knockout(r32, seed=seed)

    return TournamentResult(
        group_standings=group_result.standings,
        group_matches=group_result.matches,
        third_place_qualifiers=group_result.third_place_qualifiers,
        third_place_groups=group_result.third_place_groups,
        knockout_result=knockout,
        champion=knockout.champion,
    )

def compute_team_advancement(tournament: TournamentResult) -> dict[str, str]:
    """Compute the highest phase reached by each team in a tournament.

    Returns a dict mapping each of the 48 team names to their highest
    reached round (one of the 7 PHASE_ORDER values).

    Note: The `third_place` match result in `KnockoutResult` is intentionally
    skipped — SF losers are already classified as "Semifinals" and the
    Third Place match does not represent advancement beyond SF.
    """
    from data.teams import TEAMS

    # Start all 48 teams at "Group Exit"
    advancement: dict[str, str] = {}
    for team_name in TEAMS:
        advancement[team_name] = "Group Exit"

    ko = tournament.knockout_result

    # Phase helpers
    def upgrade(team: str, phase: str) -> None:
        """Upgrade team's phase if `phase` is higher than current."""
        if PHASE_ORDER.index(phase) > PHASE_ORDER.index(advancement[team]):
            advancement[team] = phase

    # Determine group stage qualifiers
    for group_letter, standings in tournament.group_standings.items():
        # Positions 1 and 2 always qualify for R32
        for standing in standings[:2]:
            upgrade(standing.team.name, "Round of 32")
        # Position 3 qualifies if the group letter is in third_place_groups
        if group_letter in tournament.third_place_groups and len(standings) >= 3:
            upgrade(standings[2].team.name, "Round of 32")

    # Knockout progression: trace winners through each round
    for match in ko.round_of_32:
        if match.winner:
            upgrade(match.winner.name, "Round of 16")

    for match in ko.round_of_16:
        if match.winner:
            upgrade(match.winner.name, "Quarterfinals")

    for match in ko.quarterfinals:
        if match.winner:
            upgrade(match.winner.name, "Semifinals")

    # Both finalists reach "Final"
    final_match = ko.final
    final_team_a = final_match.team_a.name if hasattr(final_match.team_a, 'name') else final_match.team_a
    final_team_b = final_match.team_b.name if hasattr(final_match.team_b, 'name') else final_match.team_b
    upgrade(final_team_a, "Final")
    upgrade(final_team_b, "Final")

    # Champion
    if ko.champion:
        champ_name = ko.champion.name if hasattr(ko.champion, 'name') else ko.champion
        upgrade(champ_name, "Champion")

    return advancement

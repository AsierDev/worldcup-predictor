"""Data models for database storage."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class Simulation:
    id: int
    seed: Optional[int]
    timestamp: str
    champion: str


@dataclass
class MatchRecord:
    id: int
    simulation_id: int
    match_number: int
    round_name: str
    team_a: str
    team_b: str
    score_a: int
    score_b: int
    extra_time: bool
    penalty: bool
    penalty_score_a: Optional[int]
    penalty_score_b: Optional[int]
    winner: Optional[str]


@dataclass
class GroupStandingRecord:
    id: int
    simulation_id: int
    group_name: str
    team: str
    position: int
    played: int
    won: int
    drawn: int
    lost: int
    goals_for: int
    goals_against: int
    points: int


@dataclass
class TeamAdvancementRecord:
    id: int
    simulation_id: int
    team: str
    highest_round: str  # One of the 7 phase names

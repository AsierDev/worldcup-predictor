"""Tests for team advancement computation, storage, migration, and display."""

import os
import tempfile
import pytest
from engine.knockout import simulate_full_tournament, compute_team_advancement, PHASE_ORDER
from data.teams import TEAMS
from storage.db import init_db, save_simulation, query_advancement_stats, migrate_advancement, get_connection
from cli.display import display_advancement_stats


class TestComputeTeamAdvancement:
    """Tests for compute_team_advancement() function."""

    def test_returns_48_teams(self):
        """Should return exactly 48 team entries."""
        tournament = simulate_full_tournament(seed=42)
        result = compute_team_advancement(tournament)
        assert len(result) == 48, f"Expected 48 teams, got {len(result)}"

    def test_all_teams_present(self):
        """All 48 team names from TEAMS should be present."""
        tournament = simulate_full_tournament(seed=42)
        result = compute_team_advancement(tournament)
        for team_name in TEAMS:
            assert team_name in result, f"Missing team: {team_name}"

    def test_all_phases_valid(self):
        """Every value should be one of the 7 valid PHASE_ORDER values."""
        tournament = simulate_full_tournament(seed=42)
        result = compute_team_advancement(tournament)
        for team, phase in result.items():
            assert phase in PHASE_ORDER, f"{team} has invalid phase: {phase}"

    def test_champion_is_champion(self):
        """The tournament champion should have highest_round == 'Champion'."""
        tournament = simulate_full_tournament(seed=42)
        result = compute_team_advancement(tournament)
        champion_name = tournament.champion.name
        assert result[champion_name] == "Champion", f"Champion {champion_name} has phase {result[champion_name]}"

    def test_finalist_reaches_final(self):
        """Both finalists should have 'Final' or 'Champion' as their highest round."""
        tournament = simulate_full_tournament(seed=42)
        result = compute_team_advancement(tournament)
        final_match = tournament.knockout_result.final
        final_a = final_match.team_a.name
        final_b = final_match.team_b.name
        assert result[final_a] in ("Final", "Champion"), f"Finalist {final_a} has {result[final_a]}"
        assert result[final_b] in ("Final", "Champion"), f"Finalist {final_b} has {result[final_b]}"

    def test_sf_losers_are_semifinals(self):
        """SF losers should be classified as 'Semifinals', not affected by Third Place match."""
        tournament = simulate_full_tournament(seed=42)
        result = compute_team_advancement(tournament)
        # Get SF match participants
        sf_participants = set()
        for match in tournament.knockout_result.semifinals:
            sf_participants.add(match.team_a.name)
            sf_participants.add(match.team_b.name)
        # SF losers = SF participants that are NOT in the final
        final_participants = {tournament.knockout_result.final.team_a.name, tournament.knockout_result.final.team_b.name}
        sf_losers = sf_participants - final_participants
        for team in sf_losers:
            assert result[team] == "Semifinals", f"SF loser {team} has phase {result[team]}"

    def test_group_exit_teams(self):
        """At least some teams should have 'Group Exit' (didn't qualify for R32)."""
        tournament = simulate_full_tournament(seed=42)
        result = compute_team_advancement(tournament)
        group_exits = [t for t, p in result.items() if p == "Group Exit"]
        assert len(group_exits) > 0, "Expected at least some teams with Group Exit"
        # 12 groups x 1 eliminated per group + 4 third-place non-qualifiers = 16 teams eliminated in groups
        assert len(group_exits) == 16, f"Expected 16 group exits, got {len(group_exits)}"

    def test_deterministic(self):
        """Same seed should produce identical advancement results."""
        t1 = simulate_full_tournament(seed=123)
        t2 = simulate_full_tournament(seed=123)
        r1 = compute_team_advancement(t1)
        r2 = compute_team_advancement(t2)
        assert r1 == r2, "Same seed should produce identical results"

    def test_phase_ordering_respected(self):
        """If a team reached Quarterfinals, they must appear in R32 and R16 matches."""
        tournament = simulate_full_tournament(seed=42)
        result = compute_team_advancement(tournament)
        for team, phase in result.items():
            phase_idx = PHASE_ORDER.index(phase)
            # A team at phase X must have passed through all lower knockout phases
            if phase_idx >= PHASE_ORDER.index("Round of 16"):
                # They should have won at least one R32 match
                ko = tournament.knockout_result
                found_in_r32 = any(
                    m.winner and m.winner.name == team for m in ko.round_of_32
                )
                assert found_in_r32, f"{team} at {phase} but not found as R32 winner"


class TestAdvancementStorage:
    """Tests for storage layer: save and query advancement data."""

    def _setup_db(self):
        """Create a temporary database and return its path."""
        fd, path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        init_db(path)
        return path

    def _save_simulation(self, db_path, seed):
        """Run a simulation and save it to the DB. Returns tournament result."""
        tournament = simulate_full_tournament(seed=seed)
        save_simulation(tournament, seed=seed, db_path=db_path)
        return tournament

    def test_save_and_query_all_teams(self):
        """Save a simulation and query advancement — should return all 48 teams."""
        db_path = self._setup_db()
        try:
            self._save_simulation(db_path, seed=42)
            stats = query_advancement_stats(db_path=db_path)
            assert "advancement_all" in stats
            assert len(stats["advancement_all"]) == 48
            assert stats["total_simulations"] == 1
        finally:
            os.unlink(db_path)

    def test_percentages_sum_to_100(self):
        """For each team, the sum of all phase percentages should be ~100%."""
        db_path = self._setup_db()
        try:
            for seed in [42, 43, 44]:
                self._save_simulation(db_path, seed=seed)
            stats = query_advancement_stats(db_path=db_path)
            for team_data in stats["advancement_all"]:
                total = sum(
                    team_data[f"{p.lower().replace(' ', '_')}_pct"]
                    for p in PHASE_ORDER
                )
                assert abs(total - 100.0) < 1.0, f"{team_data['team']}: sum={total}"
        finally:
            os.unlink(db_path)

    def test_best_phase_correct(self):
        """The best_phase should be the highest phase with non-zero percentage."""
        db_path = self._setup_db()
        try:
            self._save_simulation(db_path, seed=42)
            stats = query_advancement_stats(db_path=db_path)
            for team_data in stats["advancement_all"]:
                best = team_data["best_phase"]
                # The champion_pct should be > 0 for the champion
                if team_data["champion_pct"] > 0:
                    assert best == "Champion"
                elif team_data["final_pct"] > 0:
                    assert best in ("Final", "Champion")
                elif team_data["semifinals_pct"] > 0:
                    assert best in ("Semifinals", "Final", "Champion")
        finally:
            os.unlink(db_path)

    def test_single_team_query(self):
        """Query with equipo filter should return single team data."""
        db_path = self._setup_db()
        try:
            self._save_simulation(db_path, seed=42)
            stats = query_advancement_stats(db_path=db_path, equipo="España")
            assert "advancement_team" in stats
            assert stats["advancement_team"]["team"] == "España"
            assert "advancement_all" not in stats
        finally:
            os.unlink(db_path)

    def test_range_filter(self):
        """Query with desde_sim/hasta_sim should filter correctly."""
        db_path = self._setup_db()
        try:
            self._save_simulation(db_path, seed=1)
            self._save_simulation(db_path, seed=2)
            self._save_simulation(db_path, seed=3)
            # Query only sim 2-3
            stats = query_advancement_stats(db_path=db_path, desde_sim=2, hasta_sim=3)
            assert stats["total_simulations"] == 2
            # Verify each team's percentages sum to ~100%
            for team_data in stats["advancement_all"]:
                total = sum(
                    team_data[f"{p.lower().replace(' ', '_')}_pct"]
                    for p in PHASE_ORDER
                )
                assert abs(total - 100.0) < 1.0
        finally:
            os.unlink(db_path)

    def test_empty_db_returns_zero(self):
        """Query on an empty database should return total_simulations=0."""
        db_path = self._setup_db()
        try:
            stats = query_advancement_stats(db_path=db_path)
            assert stats == {"total_simulations": 0}
        finally:
            os.unlink(db_path)


class TestMigration:
    """Tests for the retroactive migration function."""

    def _setup_db(self):
        """Create a temporary database and return its path."""
        fd, path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        init_db(path)
        return path

    def test_migrate_no_simulations(self):
        """Migration on empty DB should return 0."""
        db_path = self._setup_db()
        try:
            count = migrate_advancement(db_path=db_path)
            assert count == 0
        finally:
            os.unlink(db_path)

    def test_migrate_idempotent(self):
        """Running migration twice should not create duplicates (idempotent)."""
        db_path = self._setup_db()
        try:
            tournament = simulate_full_tournament(seed=42)
            save_simulation(tournament, seed=42, db_path=db_path)

            count1 = migrate_advancement(db_path=db_path)
            count2 = migrate_advancement(db_path=db_path)

            assert count1 >= 0
            assert count2 == 0  # Second run should find nothing to migrate
        finally:
            os.unlink(db_path)

    def test_migrate_populates_correctly(self):
        """Migration should produce advancement data matching compute_team_advancement()."""
        db_path = self._setup_db()
        try:
            tournament = simulate_full_tournament(seed=42)
            save_simulation(tournament, seed=42, db_path=db_path)

            # Delete advancement rows to simulate pre-feature DB
            conn = get_connection(db_path)
            conn.execute("DELETE FROM avance_equipos")
            conn.commit()
            conn.close()

            # Migrate
            count = migrate_advancement(db_path=db_path)
            assert count == 1, f"Expected 1 migrated sim, got {count}"

            # Query and verify
            stats = query_advancement_stats(db_path=db_path)
            assert stats["total_simulations"] == 1
            assert len(stats["advancement_all"]) == 48
            # Champion should be marked as Champion
            champ_data = [t for t in stats["advancement_all"] if t["champion_pct"] > 0]
            assert len(champ_data) == 1
            assert champ_data[0]["best_phase"] == "Champion"
        finally:
            os.unlink(db_path)


class TestAdvancementDisplay:
    """Tests for the display function (smoke tests — no crash)."""

    def test_display_empty_stats(self):
        """Display function should not crash with empty/zero stats."""
        display_advancement_stats({"total_simulations": 0})

    def test_display_all_teams(self):
        """Display function should not crash with valid all-teams data."""
        mock_stats = {
            "advancement_all": [
                {
                    "team": "España",
                    "best_phase": "Champion",
                    "group_exit_pct": 0.0,
                    "round_of_32_pct": 20.0,
                    "round_of_16_pct": 20.0,
                    "quarterfinals_pct": 20.0,
                    "semifinals_pct": 10.0,
                    "final_pct": 10.0,
                    "champion_pct": 20.0,
                },
                {
                    "team": "Francia",
                    "best_phase": "Final",
                    "group_exit_pct": 0.0,
                    "round_of_32_pct": 40.0,
                    "round_of_16_pct": 20.0,
                    "quarterfinals_pct": 10.0,
                    "semifinals_pct": 10.0,
                    "final_pct": 20.0,
                    "champion_pct": 0.0,
                },
            ],
            "total_simulations": 5,
        }
        display_advancement_stats(mock_stats)

    def test_display_single_team(self):
        """Display function should not crash with single-team data."""
        mock_stats = {
            "advancement_team": {
                "team": "España",
                "best_phase": "Champion",
                "group_exit_pct": 0.0,
                "round_of_32_pct": 20.0,
                "round_of_16_pct": 20.0,
                "quarterfinals_pct": 20.0,
                "semifinals_pct": 10.0,
                "final_pct": 10.0,
                "champion_pct": 20.0,
            },
            "total_simulations": 5,
        }
        display_advancement_stats(mock_stats)

    def test_display_missing_data(self):
        """Display function should not crash when no advancement keys present."""
        display_advancement_stats({"total_simulations": 10})

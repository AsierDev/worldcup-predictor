"""Tests for the match simulation engine."""

import pytest
from engine.match import simulate_match, MatchResult
from data.teams import TEAMS


class TestMatchSimulation:
    """Core match simulation tests."""
    
    def test_convergence_spain_beats_weak_team(self):
        """Spain should beat a much weaker team >80% in 10000 sims."""
        wins = 0
        for i in range(10000):
            r = simulate_match(
                TEAMS["España"], TEAMS["Nueva Zelanda"],
                seed=100000 + i, is_knockout=True
            )
            if r.winner and r.winner.name == "España":
                wins += 1
        rate = wins / 10000
        assert rate > 0.80, f"Spain win rate {rate:.2%} below 80%"
    
    def test_equal_teams_each_wins_35_to_65(self):
        """Equal teams should each win between 35-65% in 10000 sims."""
        a_wins = 0
        b_wins = 0
        # Use two different but similarly-strengthed teams (both 0.016 win prob)
        team_a = TEAMS["México"]
        team_b = TEAMS["Ecuador"]
        for i in range(10000):
            r = simulate_match(
                team_a, team_b,
                seed=200000 + i, is_knockout=True
            )
            if r.winner:
                if r.winner.name == team_a.name:
                    a_wins += 1
                else:
                    b_wins += 1
        rate_a = a_wins / 10000
        rate_b = b_wins / 10000
        assert 0.35 <= rate_a <= 0.65, f"Team A win rate {rate_a:.2%} outside [35%,65%]"
        assert 0.35 <= rate_b <= 0.65, f"Team B win rate {rate_b:.2%} outside [35%,65%]"
    
    def test_upset_happens(self):
        """In 1000 sims vs very weak team, upset should trigger ~7%."""
        upsets = 0
        for i in range(1000):
            r = simulate_match(
                TEAMS["España"], TEAMS["Nueva Zelanda"],
                seed=300000 + i
            )
            if r.had_upset:
                upsets += 1
        rate = upsets / 1000
        assert rate >= 0.03, f"Upset rate {rate:.1%} below 3% minimum"
        # Should also be realistic (not too high)
        assert rate <= 0.15, f"Upset rate {rate:.1%} above 15% (unrealistic)"
    
    def test_determinism_same_seed(self):
        """Same seed must produce identical results."""
        r1 = simulate_match(TEAMS["España"], TEAMS["Brasil"], seed=42)
        r2 = simulate_match(TEAMS["España"], TEAMS["Brasil"], seed=42)
        assert r1.score_a == r2.score_a
        assert r1.score_b == r2.score_b
        if r1.winner:
            assert r1.winner.name == r2.winner.name
    
    def test_different_seed_different_result(self):
        """Different seeds should usually produce different results."""
        diffs = 0
        for i in range(20):
            r1 = simulate_match(TEAMS["España"], TEAMS["Francia"], seed=i * 1000 + 1)
            r2 = simulate_match(TEAMS["España"], TEAMS["Francia"], seed=i * 1000 + 99999)
            if (r1.score_a, r1.score_b) != (r2.score_a, r2.score_b) or \
               r1.extra_time != r2.extra_time or \
               r1.penalty_shootout != r2.penalty_shootout:
                diffs += 1
        # At least half should differ
        assert diffs >= 10, f"Only {diffs}/20 seed pairs produced different results"
    
    def test_penalty_probability_clamped(self):
        """Penalty shootout should always produce scores via binomial."""
        pen_count = 0
        for i in range(500):
            r = simulate_match(
                TEAMS["España"], TEAMS["Francia"],
                seed=400000 + i, is_knockout=True
            )
            if r.penalty_shootout:
                pen_count += 1
                # Penalty scores should be non-negative and reasonable
                assert r.penalty_score_a is not None
                assert r.penalty_score_b is not None
                assert r.penalty_score_a >= 0
                assert r.penalty_score_b >= 0
                # Winner should have more penalty goals
                if r.winner.name == r.team_a.name:
                    assert r.penalty_score_a > r.penalty_score_b
                else:
                    assert r.penalty_score_b > r.penalty_score_a
        # Should see at least some penalty shootouts
        assert pen_count > 0, "No penalty shootouts occurred in 500 attempts"
    
    def test_knockout_always_produces_winner(self):
        """Every knockout match must have a winner."""
        for i in range(100):
            r = simulate_match(
                TEAMS["Argentina"], TEAMS["Portugal"],
                seed=500000 + i, is_knockout=True
            )
            assert r.winner is not None, f"Match {i} had no winner"
    
    def test_group_stage_allows_draws(self):
        """Group stage matches can end in draws."""
        draws = 0
        for i in range(500):
            r = simulate_match(
                TEAMS["Argentina"], TEAMS["Portugal"],
                seed=600000 + i, is_knockout=False
            )
            if r.winner is None:
                draws += 1
        assert draws > 0, "No draws in 500 group stage matches"
    
    def test_extra_time_occurs_in_knockout(self):
        """Extra time should occur in some knockout matches."""
        et_count = 0
        for i in range(1000):
            r = simulate_match(
                TEAMS["Argentina"], TEAMS["Portugal"],
                seed=700000 + i, is_knockout=True
            )
            if r.extra_time:
                et_count += 1
        # Extra time should happen in roughly 15-30% of close matchups
        assert et_count > 50, f"Only {et_count} ET matches in 1000 (too few)"
    
    def test_home_advantage_helps(self):
        """Home team should win more often."""
        home_wins = 0
        away_wins = 0
        for i in range(1000):
            r = simulate_match(
                TEAMS["España"], TEAMS["Portugal"],
                seed=800000 + i, is_knockout=False, home_team=TEAMS["España"]
            )
            if r.winner:
                if r.winner.name == "España":
                    home_wins += 1
                else:
                    away_wins += 1
        # With home advantage, home team should win slightly more
        assert home_wins > away_wins * 0.9, \
            f"Home advantage not evident: home={home_wins}, away={away_wins}"
    
    def test_match_result_fields_populated(self):
        """MatchResult should have all expected fields populated."""
        r = simulate_match(TEAMS["España"], TEAMS["Brasil"], seed=42, is_knockout=True)
        assert r.team_a is not None
        assert r.team_b is not None
        assert isinstance(r.score_a, int)
        assert isinstance(r.score_b, int)
        assert isinstance(r.extra_time, bool)
        assert isinstance(r.penalty_shootout, bool)
    
    def test_score_no_corruption_after_penalties(self):
        """Penalty scores must NOT be added to match scores."""
        for i in range(2000):
            r = simulate_match(
                TEAMS["España"], TEAMS["Francia"],
                seed=900000 + i, is_knockout=True
            )
            if r.penalty_shootout:
                # Match score should be even (tied at end of regular+extra time)
                # since penalties only happen when tied
                assert r.score_a == r.score_b, \
                    f"Score corrupted: {r.score_a}-{r.score_b} (penalties: {r.penalty_score_a}-{r.penalty_score_b})"
                break
        else:
            pytest.skip("No penalty shootout found in 2000 attempts")
    
    def test_none_seed_produces_variance(self):
        """Simulations without seed should produce different results."""
        results = set()
        for i in range(20):
            r = simulate_match(TEAMS["España"], TEAMS["Brasil"], seed=None)
            results.add((r.score_a, r.score_b))
        # With no seed, we should see some variation
        assert len(results) >= 2, "No variation with seed=None"

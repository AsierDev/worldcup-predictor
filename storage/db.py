"""SQLite storage for simulation results."""

import sqlite3
import time
from typing import Optional, Any

from engine.match import MatchResult
from engine.group_stage import GroupStanding, GroupStageResult
from engine.knockout import KnockoutResult, TournamentResult


DB_PATH = "mundial.db"


def get_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    """Get a database connection with foreign keys enabled."""
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: str = DB_PATH) -> None:
    """Create tables if they don't exist."""
    conn = get_connection(db_path)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS simulaciones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            seed INTEGER,
            timestamp TEXT NOT NULL,
            champion TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS partidos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            simulation_id INTEGER NOT NULL,
            match_number INTEGER NOT NULL,
            round_name TEXT NOT NULL,
            team_a TEXT NOT NULL,
            team_b TEXT NOT NULL,
            score_a INTEGER NOT NULL,
            score_b INTEGER NOT NULL,
            extra_time INTEGER NOT NULL DEFAULT 0,
            penalty INTEGER NOT NULL DEFAULT 0,
            penalty_score_a INTEGER,
            penalty_score_b INTEGER,
            winner TEXT,
            FOREIGN KEY (simulation_id) REFERENCES simulaciones(id)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS clasificacion_grupos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            simulation_id INTEGER NOT NULL,
            group_name TEXT NOT NULL,
            team TEXT NOT NULL,
            position INTEGER NOT NULL,
            played INTEGER NOT NULL,
            won INTEGER NOT NULL,
            drawn INTEGER NOT NULL,
            lost INTEGER NOT NULL,
            goals_for INTEGER NOT NULL,
            goals_against INTEGER NOT NULL,
            points INTEGER NOT NULL,
            FOREIGN KEY (simulation_id) REFERENCES simulaciones(id)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS avance_equipos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            simulation_id INTEGER NOT NULL,
            team TEXT NOT NULL,
            highest_round TEXT NOT NULL,
            FOREIGN KEY (simulation_id) REFERENCES simulaciones(id)
        )
    """)
    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_avance_sim_team ON avance_equipos(simulation_id, team)
    """)
    conn.commit()
    conn.close()


def save_simulation(
    tournament: TournamentResult,
    seed: Optional[int] = None,
    db_path: str = DB_PATH,
) -> int:
    """
    Save a complete tournament simulation to the database.
    Returns the simulation ID.
    """
    init_db(db_path)
    conn = get_connection(db_path)

    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")

    # Insert simulation record
    cursor = conn.execute(
        "INSERT INTO simulaciones (seed, timestamp, champion) VALUES (?, ?, ?)",
        (seed, timestamp, tournament.champion.name),
    )
    sim_id = cursor.lastrowid

    # Save all matches (group stage + knockout)
    all_matches = list(tournament.group_matches)
    ko = tournament.knockout_result
    all_matches.extend(ko.round_of_32)
    all_matches.extend(ko.round_of_16)
    all_matches.extend(ko.quarterfinals)
    all_matches.extend(ko.semifinals)
    all_matches.append(ko.third_place)
    all_matches.append(ko.final)

    for match in all_matches:
        conn.execute(
            """INSERT INTO partidos
               (simulation_id, match_number, round_name, team_a, team_b,
                score_a, score_b, extra_time, penalty, penalty_score_a, penalty_score_b, winner)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                sim_id,
                match.match_number or 0,
                match.round_name or "",
                match.team_a.name,
                match.team_b.name,
                match.score_a,
                match.score_b,
                1 if match.extra_time else 0,
                1 if match.penalty_shootout else 0,
                match.penalty_score_a,
                match.penalty_score_b,
                match.winner.name if match.winner else None,
            ),
        )

    # Save group standings
    for group_letter, standings in tournament.group_standings.items():
        for pos, standing in enumerate(standings, 1):
            conn.execute(
                """INSERT INTO clasificacion_grupos
                   (simulation_id, group_name, team, position, played, won, drawn, lost,
                    goals_for, goals_against, points)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    sim_id,
                    group_letter,
                    standing.team.name,
                    pos,
                    standing.played,
                    standing.won,
                    standing.drawn,
                    standing.lost,
                    standing.goals_for,
                    standing.goals_against,
                    standing.points,
                ),
            )

    # Save advancement data
    from engine.knockout import compute_team_advancement

    advancement = compute_team_advancement(tournament)
    for team_name, highest_round in advancement.items():
        conn.execute(
            "INSERT INTO avance_equipos (simulation_id, team, highest_round) VALUES (?, ?, ?)",
            (sim_id, team_name, highest_round),
        )

    conn.commit()
    conn.close()
    return sim_id


def _build_where(
    desde_sim: Optional[int] = None,
    hasta_sim: Optional[int] = None,
    prefix: str = "",
    extra: Optional[str] = None,
) -> tuple[str, list]:
    """Build a WHERE clause from range filters plus an optional extra condition."""
    clauses = []
    params = []
    if desde_sim is not None:
        clauses.append(f"{prefix}id >= ?")
        params.append(desde_sim)
    if hasta_sim is not None:
        clauses.append(f"{prefix}id <= ?")
        params.append(hasta_sim)
    if extra is not None:
        clauses.append(extra)
    if clauses:
        return "WHERE " + " AND ".join(clauses), params
    return "", params


def query_stats(
    db_path: str = DB_PATH,
    top: Optional[int] = None,
    equipo: Optional[str] = None,
    sorpresas: bool = False,
    desde_sim: Optional[int] = None,
    hasta_sim: Optional[int] = None,
) -> dict:
    """
    Query stored simulation statistics.

    Returns a dict with relevant statistics based on the filters.
    """
    init_db(db_path)
    conn = get_connection(db_path)
    conn.row_factory = sqlite3.Row
    result = {}

    # Top N champions
    if top is not None:
        where, params = _build_where(desde_sim, hasta_sim)
        rows = conn.execute(
            f"SELECT champion, COUNT(*) as count FROM simulaciones {where} "
            f"GROUP BY champion ORDER BY count DESC LIMIT ?",
            params + [top],
        ).fetchall()
        total = conn.execute(
            f"SELECT COUNT(*) FROM simulaciones {where}", params
        ).fetchone()[0]
        result["top_champions"] = [
            {"team": row["champion"], "count": row["count"],
             "percentage": round(row["count"] / total * 100, 1) if total > 0 else 0}
            for row in rows
        ]
        result["total_simulations"] = total

    # Team-specific stats
    if equipo is not None:
        # Champion count
        where, params = _build_where(
            desde_sim, hasta_sim, extra="champion = ?"
        )
        champ_count = conn.execute(
            f"SELECT COUNT(*) FROM simulaciones {where}",
            params + [equipo],
        ).fetchone()[0]

        # Semifinal appearances (reached final or 3rd place)
        where, params = _build_where(
            desde_sim, hasta_sim,
            prefix="s.",
            extra="p.round_name IN ('Semifinals', 'Third Place', 'Final') AND (p.team_a = ? OR p.team_b = ?)",
        )
        semi_count = conn.execute(
            f"""SELECT COUNT(*) FROM partidos p JOIN simulaciones s ON p.simulation_id = s.id
                {where}""",
            params + [equipo, equipo],
        ).fetchone()[0]

        # Average goals per match
        where, params = _build_where(
            desde_sim, hasta_sim,
            prefix="s.",
            extra="(p.team_a = ? OR p.team_b = ?)",
        )
        goals = conn.execute(
            f"""SELECT AVG(CASE WHEN team_a = ? THEN score_a ELSE score_b END) as avg_goals
                FROM partidos p JOIN simulaciones s ON p.simulation_id = s.id
                {where}""",
            params + [equipo, equipo, equipo],
        ).fetchone()

        total_for_pct = result.get("total_simulations", 0)
        result["team_stats"] = {
            "team": equipo,
            "champion_count": champ_count,
            "champion_pct": round(champ_count / total_for_pct * 100, 1) if total_for_pct > 0 else None,
            "semifinal_appearances": semi_count,
            "avg_goals_per_match": round(goals["avg_goals"], 2) if goals["avg_goals"] else 0,
        }

    # Underdog surprises
    if sorpresas:
        where, params = _build_where(
            desde_sim, hasta_sim,
            extra="champion NOT IN ('España','Francia','Inglaterra','Argentina','Portugal','Brasil','Alemania','Países Bajos')",
        )
        rows = conn.execute(
            f"""SELECT champion, COUNT(*) as count FROM simulaciones {where}
                GROUP BY champion ORDER BY count DESC""",
            params,
        ).fetchall()
        result["surprises"] = [
            {"team": row["champion"], "count": row["count"]} for row in rows
        ]

    conn.close()
    return result

def query_advancement_stats(
    db_path: str = DB_PATH,
    equipo: Optional[str] = None,
    desde_sim: Optional[int] = None,
    hasta_sim: Optional[int] = None,
) -> dict:
    """Query team advancement statistics from avance_equipos.

    Returns:
        dict with keys:
            - "advancement_all": list of per-team dicts (only when equipo is None)
            - "advancement_team": single team dict (only when equipo is specified)
            - "total_simulations": int
    """
    init_db(db_path)

    from engine.knockout import PHASE_ORDER

    conn = get_connection(db_path)

    # Build WHERE clause
    conditions = []
    params: list = []
    if equipo:
        conditions.append("ae.team = ?")
        params.append(equipo)
    if desde_sim is not None:
        conditions.append("ae.simulation_id >= ?")
        params.append(desde_sim)
    if hasta_sim is not None:
        conditions.append("ae.simulation_id <= ?")
        params.append(hasta_sim)

    where_clause = ""
    if conditions:
        where_clause = "WHERE " + " AND ".join(conditions)

    # Query raw counts per team per phase
    query = f"""
        SELECT ae.team, ae.highest_round, COUNT(*) as count
        FROM avance_equipos ae
        {where_clause}
        GROUP BY ae.team, ae.highest_round
    """
    rows = conn.execute(query, params).fetchall()

    # Get total simulations for percentage calculation
    total_sql = "SELECT COUNT(DISTINCT simulation_id) as total FROM avance_equipos"
    total_params: list = []
    if desde_sim is not None:
        total_sql += " WHERE simulation_id >= ?"
        total_params.append(desde_sim)
    if hasta_sim is not None and desde_sim is None:
        total_sql += " WHERE simulation_id <= ?"
        total_params.append(hasta_sim)
    elif hasta_sim is not None:
        total_sql += " AND simulation_id <= ?"
        total_params.append(hasta_sim)

    total_result = conn.execute(total_sql, total_params).fetchone()
    total_simulations = total_result[0] if total_result else 0
    conn.close()

    if total_simulations == 0:
        return {"total_simulations": 0}

    # Aggregate per team
    team_data: dict[str, dict[str, int]] = {}
    for team, phase, count in rows:
        if team not in team_data:
            team_data[team] = {p: 0 for p in PHASE_ORDER}
        team_data[team][phase] = count

    def build_entry(name: str, counts: dict) -> dict:
        """Build a per-team stats entry."""
        total = sum(counts.values())
        pcts = {f"{p.lower().replace(' ', '_')}_pct": round(counts[p] / total_simulations * 100, 2) for p in PHASE_ORDER}
        # Best phase: highest phase with non-zero count
        best = "Group Exit"
        for p in PHASE_ORDER:
            if counts[p] > 0:
                best = p
        return {"team": name, "best_phase": best, **pcts}

    if equipo:
        if equipo in team_data:
            return {
                "advancement_team": build_entry(equipo, team_data[equipo]),
                "total_simulations": total_simulations,
            }
        return {"total_simulations": total_simulations}

    all_teams = [build_entry(name, counts) for name, counts in team_data.items()]
    # Sort by champion_pct descending
    all_teams.sort(key=lambda x: x["champion_pct"], reverse=True)

    return {
        "advancement_all": all_teams,
        "total_simulations": total_simulations,
    }


def migrate_advancement(db_path: str = DB_PATH) -> int:
    """Retroactively populate avance_equipos for existing simulations.

    Derives each team's highest round from clasificacion_grupos and partidos tables.
    Skips simulations that already have advancement data.

    Returns the number of simulations migrated.
    """
    init_db(db_path)

    from engine.knockout import PHASE_ORDER

    conn = get_connection(db_path)

    # Find simulations without advancement data
    sims = conn.execute("""
        SELECT DISTINCT s.id, s.champion
        FROM simulaciones s
        LEFT JOIN avance_equipos ae ON s.id = ae.simulation_id
        WHERE ae.id IS NULL
    """).fetchall()

    if not sims:
        conn.close()
        return 0

    count = 0
    for sim_id, champion in sims:
        # Start all teams at Group Exit
        advancement: dict[str, str] = {}

        # Get all teams from group standings
        all_teams = conn.execute(
            "SELECT DISTINCT team FROM clasificacion_grupos WHERE simulation_id = ?",
            (sim_id,),
        ).fetchall()
        for (team,) in all_teams:
            advancement[team] = "Group Exit"

        # Positions 1-2 in each group -> R32
        for (team,) in conn.execute(
            "SELECT team FROM clasificacion_grupos WHERE simulation_id = ? AND position IN (1, 2)",
            (sim_id,),
        ):
            if team in advancement:
                if PHASE_ORDER.index("Round of 32") > PHASE_ORDER.index(advancement[team]):
                    advancement[team] = "Round of 32"

        # Any team in R32 matches that isn't already R32 -> position 3 qualifier
        for (team,) in conn.execute(
            "SELECT team_a FROM partidos WHERE simulation_id = ? AND round_name = 'Round of 32' UNION "
            "SELECT team_b FROM partidos WHERE simulation_id = ? AND round_name = 'Round of 32'",
            (sim_id, sim_id),
        ):
            if team in advancement and advancement[team] == "Group Exit":
                advancement[team] = "Round of 32"

        # Winners of R32 -> R16
        for (team,) in conn.execute(
            "SELECT winner FROM partidos WHERE simulation_id = ? AND round_name = 'Round of 32' AND winner IS NOT NULL",
            (sim_id,),
        ):
            if team in advancement:
                if PHASE_ORDER.index("Round of 16") > PHASE_ORDER.index(advancement[team]):
                    advancement[team] = "Round of 16"

        # Winners of R16 -> QF
        for (team,) in conn.execute(
            "SELECT winner FROM partidos WHERE simulation_id = ? AND round_name = 'Round of 16' AND winner IS NOT NULL",
            (sim_id,),
        ):
            if team in advancement:
                if PHASE_ORDER.index("Quarterfinals") > PHASE_ORDER.index(advancement[team]):
                    advancement[team] = "Quarterfinals"

        # Winners of QF -> SF
        for (team,) in conn.execute(
            "SELECT winner FROM partidos WHERE simulation_id = ? AND round_name = 'Quarterfinals' AND winner IS NOT NULL",
            (sim_id,),
        ):
            if team in advancement:
                if PHASE_ORDER.index("Semifinals") > PHASE_ORDER.index(advancement[team]):
                    advancement[team] = "Semifinals"

        # Both Final participants -> Final
        for (team,) in conn.execute(
            "SELECT team_a FROM partidos WHERE simulation_id = ? AND round_name = 'Final' UNION "
            "SELECT team_b FROM partidos WHERE simulation_id = ? AND round_name = 'Final'",
            (sim_id, sim_id),
        ):
            if team in advancement:
                if PHASE_ORDER.index("Final") > PHASE_ORDER.index(advancement[team]):
                    advancement[team] = "Final"

        # Champion
        if champion and champion in advancement:
            advancement[champion] = "Champion"

        # Insert
        for team_name, highest_round in advancement.items():
            conn.execute(
                "INSERT INTO avance_equipos (simulation_id, team, highest_round) VALUES (?, ?, ?)",
                (sim_id, team_name, highest_round),
            )
        count += 1

    conn.commit()
    conn.close()
    return count

"""HTML report export for simulation results."""

import json
from typing import Optional
from engine.knockout import TournamentResult
from storage.db import query_stats


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Mundial Predictor 2026 \u2014 Report</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
               background: #1a1a2e; color: #e0e0e0; padding: 2rem; }
        h1 { text-align: center; color: #ffd700; margin-bottom: 2rem; font-size: 2.5rem; }
        h2 { color: #4ecdc4; margin: 2rem 0 1rem; border-bottom: 2px solid #4ecdc4; padding-bottom: 0.5rem; }
        .card { background: #16213e; border-radius: 12px; padding: 1.5rem; margin-bottom: 1.5rem;
                box-shadow: 0 4px 6px rgba(0,0,0,0.3); }
        .champion-badge { background: linear-gradient(135deg, #ffd700, #ffaa00); color: #1a1a2e;
                         padding: 0.5rem 1rem; border-radius: 8px; font-weight: bold; display: inline-block; }
        table { width: 100%; border-collapse: collapse; margin: 1rem 0; }
        th, td { padding: 0.75rem; text-align: left; border-bottom: 1px solid #2a2a4a; }
        th { color: #4ecdc4; font-weight: 600; }
        .bar-container { background: #2a2a4a; border-radius: 4px; height: 24px; margin: 4px 0; overflow: hidden; }
        .bar { background: linear-gradient(90deg, #4ecdc4, #44b3aa); height: 100%;
               display: flex; align-items: center; padding-left: 8px; font-size: 0.85rem;
               font-weight: bold; color: #1a1a2e; transition: width 0.3s; }
        .surprise { background: linear-gradient(90deg, #ff6b6b, #ee5a24); }
        .match-card { display: inline-block; background: #1a1a2e; border-radius: 8px;
                      padding: 0.75rem 1rem; margin: 0.25rem; border-left: 3px solid #4ecdc4; }
        .knockout-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 0.5rem; }
        .stats-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(250px, 1fr)); gap: 1rem; }
        .stat-value { font-size: 2rem; font-weight: bold; color: #ffd700; }
        .stat-label { color: #888; font-size: 0.9rem; }
        footer { text-align: center; margin-top: 3rem; color: #666; font-size: 0.85rem; }
    </style>
</head>
<body>
    <h1>\u26bd Mundial Predictor 2026</h1>

    <div class="card">
        <h2>\U0001f4ca Summary</h2>
        <div class="stats-grid">
            <div>
                <div class="stat-value">{{ total_sims }}</div>
                <div class="stat-label">Total Simulations</div>
            </div>
            <div>
                <div class="stat-value">{{ most_common }}</div>
                <div class="stat-label">Most Common Champion</div>
            </div>
            <div>
                <div class="stat-value">{{ avg_goals }}</div>
                <div class="stat-label">Avg Goals per Match</div>
            </div>
            <div>
                <div class="stat-value">{{ surprise_pct }}%</div>
                <div class="stat-label">Underdog Champions</div>
            </div>
        </div>
    </div>

    <div class="card">
        <h2>\U0001f3c6 Champion Distribution</h2>
        {% for champ in champions %}
        <div style="margin: 8px 0;">
            <div style="display: flex; justify-content: space-between; margin-bottom: 2px;">
                <span>{{ champ.team }}</span>
                <span>{{ champ.count }} ({{ champ.pct }}%)</span>
            </div>
            <div class="bar-container">
                <div class="bar{% if champ.is_surprise %} surprise{% endif %}"
                     style="width: {{ champ.pct * 2 }}%; min-width: 40px;">
                    {{ champ.team }}
                </div>
            </div>
        </div>
        {% endfor %}
    </div>

    {% if advancement %}
    <div class="card">
        <h2>\U0001f4ca Team Advancement Statistics</h2>
        <table>
            <thead>
                <tr>
                    <th>Team</th>
                    <th>Best</th>
                    <th>Group Exit</th>
                    <th>R32</th>
                    <th>R16</th>
                    <th>QF</th>
                    <th>SF</th>
                    <th>Final</th>
                    <th>\U0001f3c6</th>
                </tr>
            </thead>
            <tbody>
                {% for team in advancement %}
                <tr>
                    <td><strong>{{ team.team }}</strong></td>
                    <td>{{ team.best_phase }}</td>
                    <td>{{ "%.2f"|format(team.group_exit_pct) }}%</td>
                    <td>{{ "%.2f"|format(team.round_of_32_pct) }}%</td>
                    <td>{{ "%.2f"|format(team.round_of_16_pct) }}%</td>
                    <td>{{ "%.2f"|format(team.quarterfinals_pct) }}%</td>
                    <td>{{ "%.2f"|format(team.semifinals_pct) }}%</td>
                    <td>{{ "%.2f"|format(team.final_pct) }}%</td>
                    <td>{{ "%.2f"|format(team.champion_pct) }}%</td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
    {% endif %}

    {% if surprises %}
    <div class="card">
        <h2>\U0001f3b2 Underdog Champions</h2>
        <p>Teams outside the top 8 by win probability that won the tournament:</p>
        <table>
            <tr><th>Team</th><th>Times</th></tr>
            {% for s in surprises %}
            <tr><td>{{ s.team }}</td><td>{{ s.count }}</td></tr>
            {% endfor %}
        </table>
    </div>
    {% endif %}

    {% if last_simulation %}
    <div class="card">
        <h2>\U0001f4cb Last Simulation Details</h2>
        <p>Champion: <span class="champion-badge">{{ last_simulation.champion }}</span></p>

        <h3>Group Stage</h3>
        {% for group in last_simulation.groups %}
        <h4>Group {{ group.letter }}</h4>
        <table>
            <tr><th>#</th><th>Team</th><th>P</th><th>W</th><th>D</th><th>L</th><th>GF</th><th>GA</th><th>GD</th><th>Pts</th></tr>
            {% for team in group.standings %}
            <tr>
                <td>{{ loop.index }}</td>
                <td>{{ team.name }}</td>
                <td>{{ team.played }}</td>
                <td>{{ team.won }}</td>
                <td>{{ team.drawn }}</td>
                <td>{{ team.lost }}</td>
                <td>{{ team.goals_for }}</td>
                <td>{{ team.goals_against }}</td>
                <td>{{ team.goal_diff }}</td>
                <td><strong>{{ team.points }}</strong></td>
            </tr>
            {% endfor %}
        </table>
        {% endfor %}

        <h3>Knockout Stage</h3>
        {% for match in last_simulation.knockout_matches %}
        <div class="match-card">
            <strong>{{ match.round }}</strong>: {{ match.team_a }} {{ match.score_a }}-{{ match.score_b }} {{ match.team_b }}
            {% if match.penalty %}[{{ match.pen_a }}-{{ match.pen_b }} pens]{% endif %}
        </div>
        {% endfor %}
    </div>
    {% endif %}

    <footer>
        Generated by Mundial Predictor 2026 \u2022 {{ timestamp }}
    </footer>
</body>
</html>"""


def export_html(
    results: list,
    db_path: str = "mundial.db",
    output_path: str = "report.html",
) -> None:
    """
    Generate an HTML report from simulation results.

    Args:
        results: List of TournamentResult objects
        db_path: Path to the SQLite database
        output_path: Path to write the HTML file
    """
    from jinja2 import Template
    import datetime

    stats = query_stats(db_path=db_path, top=48, sorpresas=True)

    # Build champion distribution data
    champions = []
    for c in stats.get("top_champions", []):
        top8 = {'Espa\u00f1a','Francia','Inglaterra','Argentina','Portugal','Brasil','Alemania','Pa\u00edses Bajos'}
        champions.append({
            "team": c["team"],
            "count": c["count"],
            "pct": c["percentage"],
            "is_surprise": c["team"] not in top8,
        })

    # Surprises
    surprises = stats.get("surprises", [])

    # Total simulations
    total_sims = stats.get("total_simulations", len(results))

    # Most common champion
    most_common = champions[0]["team"] if champions else "N/A"

    # Average goals (approximate)
    avg_goals = "~3.0"

    # Surprise percentage
    top8 = {'Espa\u00f1a','Francia','Inglaterra','Argentina','Portugal','Brasil','Alemania','Pa\u00edses Bajos'}
    surprise_count = sum(s["count"] for s in surprises)
    surprise_pct = round(surprise_count / total_sims * 100, 1) if total_sims > 0 else 0

    # Advancement stats
    from storage.db import query_advancement_stats
    adv_stats = query_advancement_stats(db_path=db_path)
    advancement_data = adv_stats.get("advancement_all", [])

    # Last simulation details
    last_sim = None
    if results:
        last = results[-1]
        groups_data = []
        for gl in sorted(last.group_standings.keys()):
            standings_data = []
            for s in last.group_standings[gl]:
                standings_data.append({
                    "name": s.team.name,
                    "played": s.played, "won": s.won, "drawn": s.drawn,
                    "lost": s.lost, "goals_for": s.goals_for,
                    "goals_against": s.goals_against,
                    "goal_diff": s.goal_difference, "points": s.points,
                })
            groups_data.append({"letter": gl, "standings": standings_data})

        ko_matches = []
        ko = last.knockout_result
        all_ko = (ko.round_of_32 + ko.round_of_16 + ko.quarterfinals +
                  ko.semifinals + [ko.third_place, ko.final])
        for m in all_ko:
            ko_matches.append({
                "round": m.round_name or "",
                "team_a": m.team_a.name, "team_b": m.team_b.name,
                "score_a": m.score_a, "score_b": m.score_b,
                "penalty": m.penalty_shootout,
                "pen_a": m.penalty_score_a, "pen_b": m.penalty_score_b,
            })

        last_sim = {
            "champion": last.champion.name,
            "groups": groups_data,
            "knockout_matches": ko_matches,
        }

    template = Template(HTML_TEMPLATE)
    html = template.render(
        total_sims=total_sims,
        most_common=most_common,
        avg_goals=avg_goals,
        surprise_pct=surprise_pct,
        champions=champions,
        surprises=surprises,
        advancement=advancement_data,
        last_simulation=last_sim,
        timestamp=datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    )

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)

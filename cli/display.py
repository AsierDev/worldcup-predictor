"""Rich terminal display helpers for the Mundial Predictor."""

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, BarColumn, TextColumn, TimeRemainingColumn
from rich.tree import Tree
from rich.text import Text
from rich import box
from typing import Optional

from engine.match import MatchResult
from engine.group_stage import GroupStanding, GroupStageResult
from engine.knockout import KnockoutResult
from data.teams import Team


console = Console()


def create_console() -> Console:
    """Create a new Console instance."""
    return Console()


def display_header(text: str) -> None:
    """Display a section header."""
    console.print()
    console.rule(f"[bold yellow]{text}[/bold yellow]")
    console.print()


def display_group_stage(standings: dict[str, list[GroupStanding]]) -> None:
    """Display group stage standings in Rich tables."""
    for group_letter in sorted(standings.keys()):
        group_standings = standings[group_letter]
        table = Table(
            title=f"Group {group_letter}",
            box=box.ROUNDED,
            title_style="bold cyan",
            header_style="bold white",
        )
        table.add_column("#", justify="center", style="dim")
        table.add_column("Team", style="bold")
        table.add_column("P", justify="center")
        table.add_column("W", justify="center")
        table.add_column("D", justify="center")
        table.add_column("L", justify="center")
        table.add_column("GF", justify="center")
        table.add_column("GA", justify="center")
        table.add_column("GD", justify="center")
        table.add_column("Pts", justify="center", style="bold yellow")

        for i, standing in enumerate(group_standings, 1):
            flag = standing.team.flag_emoji or ""
            style = "green" if i <= 2 else ("yellow" if i == 3 else "red")
            table.add_row(
                str(i),
                f"{flag} {standing.team.name}",
                str(standing.played),
                str(standing.won),
                str(standing.drawn),
                str(standing.lost),
                str(standing.goals_for),
                str(standing.goals_against),
                f"{standing.goal_difference:+d}",
                str(standing.points),
                style=style,
            )

        console.print(table)
        console.print()


def display_match_result(match: MatchResult, show_detail: bool = True) -> None:
    """Display a single match result."""
    a_flag = match.team_a.flag_emoji or ""
    b_flag = match.team_b.flag_emoji or ""

    score_text = f"{a_flag} {match.team_a.name} {match.score_a} - {match.score_b} {match.team_b.name} {b_flag}"

    if match.extra_time:
        score_text += " (AET)"
    if match.penalty_shootout:
        score_text += f" [{match.penalty_score_a}-{match.penalty_score_b} pens]"

    style = "bold green" if match.winner else ""
    console.print(score_text, style=style)


def display_knockout_bracket(knockout: KnockoutResult) -> None:
    """Display the knockout bracket using Rich tree."""
    tree = Tree("[bold cyan]Knockout Bracket[/bold cyan]")

    # Round of 32
    r32_node = tree.add("[bold]Round of 32[/bold]")
    for match in knockout.round_of_32:
        flag_a = match.team_a.flag_emoji or ""
        flag_b = match.team_b.flag_emoji or ""
        winner_name = match.winner.name if match.winner else "?"
        if match.penalty_shootout:
            r32_node.add(f"M{match.match_number}: {flag_a} {match.team_a.name} {match.score_a}-{match.score_b} {match.team_b.name} {flag_b} [pens {match.penalty_score_a}-{match.penalty_score_b}] \u2192 [bold]{winner_name}[/bold]")
        else:
            r32_node.add(f"M{match.match_number}: {flag_a} {match.team_a.name} {match.score_a}-{match.score_b} {match.team_b.name} {flag_b} \u2192 [bold]{winner_name}[/bold]")

    # Round of 16
    r16_node = tree.add("[bold]Round of 16[/bold]")
    for match in knockout.round_of_16:
        winner_name = match.winner.name if match.winner else "?"
        r16_node.add(f"M{match.match_number}: {match.team_a.name} {match.score_a}-{match.score_b} {match.team_b.name} \u2192 [bold]{winner_name}[/bold]")

    # QF
    qf_node = tree.add("[bold]Quarterfinals[/bold]")
    for match in knockout.quarterfinals:
        winner_name = match.winner.name if match.winner else "?"
        qf_node.add(f"M{match.match_number}: {match.team_a.name} {match.score_a}-{match.score_b} {match.team_b.name} \u2192 [bold]{winner_name}[/bold]")

    # SF
    sf_node = tree.add("[bold]Semifinals[/bold]")
    for match in knockout.semifinals:
        winner_name = match.winner.name if match.winner else "?"
        sf_node.add(f"M{match.match_number}: {match.team_a.name} {match.score_a}-{match.score_b} {match.team_b.name} \u2192 [bold]{winner_name}[/bold]")

    # Third place
    third_node = tree.add("[bold]Third Place[/bold]")
    third_node.add(f"{knockout.third_place.team_a.name} {knockout.third_place.score_a}-{knockout.third_place.score_b} {knockout.third_place.team_b.name} \u2192 [bold]{knockout.third_place.winner.name if knockout.third_place.winner else '?'}[/bold]")

    # Final
    final_node = tree.add("[bold yellow]FINAL[/bold yellow]")
    champion = knockout.champion
    champ_flag = champion.flag_emoji or ""
    final_node.add(f"[bold green]{champ_flag} {champion.name} {knockout.final.score_a}-{knockout.final.score_b} {knockout.final.team_a.name if knockout.final.team_b.name == champion.name else knockout.final.team_b.name}[/bold green]")

    console.print(tree)


def display_champion(champion: Team) -> None:
    """Display the champion in a celebratory panel."""
    flag = champion.flag_emoji or ""
    panel = Panel(
        f"[bold yellow]\U0001f3c6 {flag} {champion.name} {flag} \U0001f3c6[/bold yellow]\n\n"
        f"[dim]2026 FIFA World Cup Champion[/dim]",
        border_style="yellow",
        title="World Champion",
    )
    console.print(panel)


def display_stats_summary(stats: dict) -> None:
    """Display statistics from the query_stats function."""
    if "top_champions" in stats:
        table = Table(title="Top Champions", box=box.ROUNDED)
        table.add_column("Team", style="bold")
        table.add_column("Titles", justify="center")
        table.add_column("%", justify="right")
        for c in stats["top_champions"]:
            table.add_row(c["team"], str(c["count"]), f"{c['percentage']}%")
        console.print(table)

    if "total_simulations" in stats:
        console.print(f"\nTotal simulations: [bold]{stats['total_simulations']}[/bold]")

    if "team_stats" in stats:
        ts = stats["team_stats"]
        console.print(f"\n[bold]{ts['team']} Statistics:[/bold]")
        console.print(f"  Championships: {ts['champion_count']}")
        console.print(f"  Semifinal appearances: {ts['semifinal_appearances']}")
        console.print(f"  Avg goals per match: {ts['avg_goals_per_match']}")

    if "surprises" in stats:
        console.print("\n[bold yellow]Underdog Champions:[/bold yellow]")
        for s in stats["surprises"]:
            console.print(f"  {s['team']}: {s['count']} times")


def display_advancement_stats(stats: dict) -> None:
    """Display advancement statistics for all teams or a single team."""
    if not stats or ("advancement_all" not in stats and "advancement_team" not in stats):
        if stats.get("total_simulations", 0) == 0:
            console.print("[yellow]No advancement data found. Run simulations first or use 'migrar-avance' to populate from existing data.[/yellow]")
        else:
            console.print("[yellow]No advancement data found.[/yellow]")
        return

    console.print(f"\n[dim]Based on {stats.get('total_simulations', 0)} simulations[/dim]")

    if "advancement_all" in stats:
        table = Table(title="Team Advancement Statistics", box=box.ROUNDED)
        table.add_column("Team", style="bold")
        table.add_column("Best", justify="center")
        table.add_column("Group%", justify="right")
        table.add_column("R32%", justify="right")
        table.add_column("R16%", justify="right")
        table.add_column("QF%", justify="right")
        table.add_column("SF%", justify="right")
        table.add_column("Final%", justify="right")
        table.add_column("\U0001f3c6%", justify="right")

        for team_data in stats["advancement_all"]:
            table.add_row(
                team_data["team"],
                team_data["best_phase"],
                f"{team_data['group_exit_pct']:.2f}%",
                f"{team_data['round_of_32_pct']:.2f}%",
                f"{team_data['round_of_16_pct']:.2f}%",
                f"{team_data['quarterfinals_pct']:.2f}%",
                f"{team_data['semifinals_pct']:.2f}%",
                f"{team_data['final_pct']:.2f}%",
                f"{team_data['champion_pct']:.2f}%",
            )
        console.print(table)

    if "advancement_team" in stats:
        ts = stats["advancement_team"]
        console.print(f"\n[bold]{ts['team']} Advancement:[/bold]")
        console.print(f"  Best phase reached: {ts['best_phase']}")
        console.print(f"  Group Exit: {ts['group_exit_pct']:.2f}%")
        console.print(f"  Round of 32: {ts['round_of_32_pct']:.2f}%")
        console.print(f"  Round of 16: {ts['round_of_16_pct']:.2f}%")
        console.print(f"  Quarterfinals: {ts['quarterfinals_pct']:.2f}%")
        console.print(f"  Semifinals: {ts['semifinals_pct']:.2f}%")
        console.print(f"  Final: {ts['final_pct']:.2f}%")
        console.print(f"  Champion: {ts['champion_pct']:.2f}%")


def create_progress() -> Progress:
    """Create a Rich progress bar for batch simulations."""
    return Progress(
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("{task.completed}/{task.total}"),
        TimeRemainingColumn(),
        console=console,
    )

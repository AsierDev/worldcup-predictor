"""CLI command implementations."""

import time
import click
from rich.console import Console
from rich.prompt import Confirm

from engine.knockout import simulate_full_tournament
from engine.match import MatchResult
from storage.db import init_db, save_simulation, query_stats
from cli.display import (
    console, display_header, display_group_stage, display_match_result,
    display_knockout_bracket, display_champion, display_stats_summary,
    display_advancement_stats, create_progress,
)
from cli.export_html import export_html


def cmd_simular(cantidad: int, seed: int | None, export_html_flag: bool, db_path: str) -> None:
    """Run batch simulations."""
    init_db(db_path)

    start_time = time.time()
    champions = {}
    all_results = []

    console.print(f"\n[bold]Running {cantidad} simulations...[/bold]\n")

    with create_progress() as progress:
        task = progress.add_task("Simulating...", total=cantidad)

        for i in range(cantidad):
            sim_seed = seed + i if seed is not None else None
            result = simulate_full_tournament(seed=sim_seed)
            save_simulation(result, seed=sim_seed, db_path=db_path)
            all_results.append(result)

            champ = result.champion.name
            champions[champ] = champions.get(champ, 0) + 1

            progress.update(task, advance=1)

    elapsed = time.time() - start_time

    # Summary
    console.print(f"\n[bold green]\u2713 Completed {cantidad} simulations in {elapsed:.1f}s[/bold green]")
    console.print(f"  Average: {elapsed/cantidad*1000:.0f}ms per simulation\n")

    # Top 10 champions
    sorted_champs = sorted(champions.items(), key=lambda x: -x[1])[:10]
    from rich.table import Table
    from rich import box
    table = Table(title="Top 10 Champions", box=box.ROUNDED)
    table.add_column("#", justify="center")
    table.add_column("Team", style="bold")
    table.add_column("Titles", justify="center")
    table.add_column("%", justify="right")

    for i, (team, count) in enumerate(sorted_champs, 1):
        pct = count / cantidad * 100
        table.add_row(str(i), team, str(count), f"{pct:.1f}%")

    console.print(table)

    # Surprises (champion outside top 8 by win probability)
    top8 = {'Espa\u00f1a','Francia','Inglaterra','Argentina','Portugal','Brasil','Alemania','Pa\u00edses Bajos'}
    surprise_wins = sum(c for t, c in champions.items() if t not in top8)
    console.print(f"\nUnderdog champions (outside top 8): {surprise_wins} ({surprise_wins/cantidad*100:.1f}%)")

    # Export HTML
    if export_html_flag:
        console.print("\n[bold]Exporting HTML report...[/bold]")
        export_html(all_results, db_path, "report.html")
        console.print("[green]\u2713 Report saved to report.html[/green]")


def cmd_live(seed: int | None, velocidad: str) -> None:
    """Run an interactive step-by-step simulation."""
    console.print("\n[bold yellow]\u26bd Mundial Predictor 2026 \u2014 Live Mode \u26bd[/bold yellow]\n")

    result = simulate_full_tournament(seed=seed)
    auto_advance = velocidad == "rapido"

    # Step 1: Group Stage
    display_header("FASE DE GRUPOS")
    display_group_stage(result.group_standings)

    if not auto_advance:
        input("\nPress Enter for Round of 32...")

    # Step 2: Round of 32
    display_header("ROUND OF 32")
    for match in result.knockout_result.round_of_32:
        display_match_result(match)
    console.print()

    if not auto_advance:
        input("\nPress Enter for Round of 16...")

    # Step 3: Round of 16
    display_header("ROUND OF 16")
    for match in result.knockout_result.round_of_16:
        display_match_result(match)
    console.print()

    if not auto_advance:
        input("\nPress Enter for Quarterfinals...")

    # Step 4: Quarterfinals
    display_header("QUARTERFINALS")
    for match in result.knockout_result.quarterfinals:
        display_match_result(match)
    console.print()

    if not auto_advance:
        input("\nPress Enter for Semifinals...")

    # Step 5: Semifinals
    display_header("SEMIFINALS")
    for match in result.knockout_result.semifinals:
        display_match_result(match)
    console.print()

    if not auto_advance:
        input("\nPress Enter for Third Place Match...")

    # Step 6: Third place
    display_header("THIRD PLACE \u2014 Hard Rock Stadium, Miami")
    display_match_result(result.knockout_result.third_place)
    console.print()

    if not auto_advance:
        input("\nPress Enter for the FINAL...")

    # Step 7: Final
    display_header("\U0001f3c6 FINAL \u2014 MetLife Stadium, East Rutherford, NJ \U0001f3c6")
    final = result.knockout_result.final
    display_match_result(final)
    display_champion(result.champion)

    # Step 8: Bracket summary
    display_header("BRACKET COMPLETE")
    display_knockout_bracket(result.knockout_result)

    # Save
    save_simulation(result, seed=seed)
    console.print("\n[dim]Simulation saved to mundial.db[/dim]")

    # Export option
    if Confirm.ask("\nExport to HTML?", default=False):
        export_html([result], "mundial.db", "report.html")
        console.print("[green]\u2713 Report saved to report.html[/green]")


def cmd_stats(top: int | None, equipo: str | None, sorpresas: bool,
              desde_sim: int | None, hasta_sim: int | None, db_path: str,
              avance: bool = False) -> None:
    """Query stored simulation statistics."""
    stats = query_stats(
        db_path=db_path,
        top=top,
        equipo=equipo,
        sorpresas=sorpresas,
        desde_sim=desde_sim,
        hasta_sim=hasta_sim,
    )

    # Display regular stats if any filters produced results
    if stats:
        display_stats_summary(stats)

    # Advancement stats (additive to existing output)
    if avance:
        from storage.db import query_advancement_stats
        adv_stats = query_advancement_stats(
            db_path=db_path,
            equipo=equipo,
            desde_sim=desde_sim,
            hasta_sim=hasta_sim,
        )
        display_advancement_stats(adv_stats)

    # Show message only if nothing was displayed
    if not stats and not avance:
        console.print("[yellow]No simulation data found. Run 'simular' first.[/yellow]")


def cmd_migrar_avance(db_path: str) -> None:
    """Migrate existing simulations to populate advancement data."""
    from storage.db import migrate_advancement
    console.print("[bold]Migrating advancement data for existing simulations...[/bold]")
    count = migrate_advancement(db_path=db_path)
    console.print(f"[green]\u2713 Migrated {count} simulations[/green]")


# For compatibility with stub main.py
__all__ = ["cmd_simular", "cmd_live", "cmd_stats", "cmd_migrar_avance"]

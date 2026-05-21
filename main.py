#!/usr/bin/env python3
"""Mundial Predictor 2026 \u2014 FIFA World Cup Simulator CLI."""

import click

from cli.commands import cmd_simular, cmd_live, cmd_stats, cmd_migrar_avance


@click.group()
@click.version_option(version="1.0.0", prog_name="mundial-predictor")
def cli():
    """\u26bd Mundial Predictor 2026 \u2014 Simulate the FIFA World Cup."""
    pass


@cli.command()
@click.option("--cantidad", default=100, help="Number of simulations to run")
@click.option("--seed", type=int, default=None, help="Random seed for reproducibility")
@click.option("--export-html", "export_html_flag", is_flag=True, help="Export HTML report")
@click.option("--db-path", default="mundial.db", help="SQLite database path")
def simular(cantidad: int, seed: int | None, export_html_flag: bool, db_path: str):
    """Run batch simulations of the World Cup."""
    cmd_simular(cantidad, seed, export_html_flag, db_path)


@cli.command()
@click.option("--seed", type=int, default=None, help="Random seed for reproducibility")
@click.option("--velocidad", type=click.Choice(["rapido", "paso"]), default="paso",
              help="Simulation speed: rapido (auto-advance) or paso (step-by-step)")
def live(seed: int | None, velocidad: str):
    """Run an interactive step-by-step simulation."""
    cmd_live(seed, velocidad)


@cli.command()
@click.option("--top", type=int, default=None, help="Show top N champions")
@click.option("--equipo", type=str, default=None, help="Team name for detailed stats")
@click.option("--sorpresas", is_flag=True, help="Show underdog champion surprises")
@click.option("--avance", is_flag=True, help="Show team advancement statistics")
@click.option("--desde-sim", type=int, default=None, help="Filter from simulation ID")
@click.option("--hasta-sim", type=int, default=None, help="Filter to simulation ID")
@click.option("--db-path", default="mundial.db", help="SQLite database path")
def stats(top: int | None, equipo: str | None, sorpresas: bool, avance: bool,
          desde_sim: int | None, hasta_sim: int | None, db_path: str):
    """Query stored simulation statistics."""
    cmd_stats(top, equipo, sorpresas, desde_sim, hasta_sim, db_path, avance=avance)


@cli.command()
@click.option("--db-path", default="mundial.db", help="SQLite database path")
def migrar_avance(db_path: str):
    """Migrate existing simulations to populate advancement data."""
    cmd_migrar_avance(db_path)


if __name__ == "__main__":
    cli()

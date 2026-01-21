"""CLI interface for excel-translate."""

import os
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn

from .base_handler import get_handler
from .translator import Translator, TranslatorConfig

app = typer.Typer(
    name="excel-translate",
    help="Translate Excel files using LLM while preserving all formatting.",
)
console = Console()


def get_default_output(input_path: Path) -> Path:
    """Generate default output filename."""
    stem = input_path.stem
    suffix = input_path.suffix
    return input_path.parent / f"{stem}_translated{suffix}"


@app.command()
def translate(
    input_file: Annotated[
        Path,
        typer.Argument(
            help="Input Excel file path (.xlsx or .xls)",
            exists=True,
            readable=True,
        ),
    ],
    output: Annotated[
        Path | None,
        typer.Option(
            "-o",
            "--output",
            help="Output file path. Defaults to {input}_translated.{ext}",
        ),
    ] = None,
    target_lang: Annotated[
        str,
        typer.Option(
            "--target-lang",
            "-t",
            help="Target language for translation",
        ),
    ] = "zh",
    source_lang: Annotated[
        str,
        typer.Option(
            "--source-lang",
            "-s",
            help="Source language (auto for auto-detection)",
        ),
    ] = "auto",
    api_key: Annotated[
        str | None,
        typer.Option(
            "--api-key",
            "-k",
            help="OpenAI API key. Defaults to OPENAI_API_KEY env var",
        ),
    ] = None,
    base_url: Annotated[
        str | None,
        typer.Option(
            "--base-url",
            "-u",
            help="API base URL. Defaults to OPENAI_BASE_URL env var",
        ),
    ] = None,
    model: Annotated[
        str,
        typer.Option(
            "--model",
            "-m",
            help="Model name to use for translation",
        ),
    ] = "gpt-4o-mini",
    batch_size: Annotated[
        int,
        typer.Option(
            "--batch-size",
            "-b",
            help="Number of cells to translate per API call",
            min=1,
            max=100,
        ),
    ] = 20,
    sheets: Annotated[
        str | None,
        typer.Option(
            "--sheets",
            help="Comma-separated list of sheet names to translate. Defaults to all sheets",
        ),
    ] = None,
) -> None:
    """Translate an Excel file while preserving all formatting."""
    # Resolve API key
    resolved_api_key = api_key or os.environ.get("OPENAI_API_KEY")
    if not resolved_api_key:
        console.print("[red]Error: API key is required. Set OPENAI_API_KEY or use --api-key[/red]")
        raise typer.Exit(1)

    # Resolve base URL
    resolved_base_url = base_url or os.environ.get("OPENAI_BASE_URL")

    # Resolve output path
    output_path = output or get_default_output(input_file)

    # Parse sheet names
    sheet_names = None
    if sheets:
        sheet_names = [s.strip() for s in sheets.split(",") if s.strip()]

    # Create translator config
    config = TranslatorConfig(
        api_key=resolved_api_key,
        base_url=resolved_base_url,
        model=model,
        source_lang=source_lang,
        target_lang=target_lang,
        batch_size=batch_size,
    )

    try:
        # Load the Excel file
        console.print(f"[cyan]Loading:[/cyan] {input_file}")
        handler = get_handler(input_file)

        # Show sheet info
        all_sheets = handler.get_sheet_names()
        console.print(f"[cyan]Sheets found:[/cyan] {', '.join(all_sheets)}")

        if sheet_names:
            invalid_sheets = set(sheet_names) - set(all_sheets)
            if invalid_sheets:
                console.print(f"[yellow]Warning: Sheets not found: {', '.join(invalid_sheets)}[/yellow]")
            sheet_names = [s for s in sheet_names if s in all_sheets]
            console.print(f"[cyan]Processing sheets:[/cyan] {', '.join(sheet_names)}")

        # Get cells to translate
        cells = handler.get_translatable_cells(sheet_names)
        total_cells = len(cells)

        if total_cells == 0:
            console.print("[yellow]No translatable cells found.[/yellow]")
            handler.save(output_path)
            console.print(f"[green]Saved (unchanged):[/green] {output_path}")
            return

        console.print(f"[cyan]Cells to translate:[/cyan] {total_cells}")
        console.print(f"[cyan]Target language:[/cyan] {target_lang}")
        console.print(f"[cyan]Model:[/cyan] {model}")
        console.print()

        # Create translator
        translator = Translator(config)

        # Translate with progress bar
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=console,
        ) as progress:
            task = progress.add_task("Translating...", total=total_cells)

            def update_progress(current: int, total: int) -> None:
                progress.update(task, completed=current)

            translated_count = handler.translate(
                translator=translator,
                output_path=output_path,
                sheet_names=sheet_names,
                progress_callback=update_progress,
            )

        console.print()
        console.print(f"[green]Translation complete![/green]")
        console.print(f"[green]Cells translated:[/green] {translated_count}")
        console.print(f"[green]Output saved to:[/green] {output_path}")

    except FileNotFoundError as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)
    except ValueError as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)
    except Exception as e:
        console.print(f"[red]Error during translation: {e}[/red]")
        raise typer.Exit(1)


@app.command()
def info(
    input_file: Annotated[
        Path,
        typer.Argument(
            help="Input Excel file path",
            exists=True,
            readable=True,
        ),
    ],
) -> None:
    """Show information about an Excel file."""
    try:
        handler = get_handler(input_file)
        sheets = handler.get_sheet_names()
        cells = handler.get_translatable_cells()

        console.print(f"[cyan]File:[/cyan] {input_file}")
        console.print(f"[cyan]Format:[/cyan] {input_file.suffix}")
        console.print(f"[cyan]Sheets:[/cyan] {len(sheets)}")
        for sheet in sheets:
            sheet_cells = [c for c in cells if c.sheet_name == sheet]
            console.print(f"  - {sheet}: {len(sheet_cells)} translatable cells")
        console.print(f"[cyan]Total translatable cells:[/cyan] {len(cells)}")

    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


if __name__ == "__main__":
    app()

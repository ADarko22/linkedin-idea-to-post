from __future__ import annotations

import re
from typing import Any

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from linkedin_idea_to_post.config import AppConfig
from linkedin_idea_to_post.domain.insights import TopicCluster
from linkedin_idea_to_post.domain.post import Post

_URL_PATTERN = re.compile(r"https?://[^\s<>\"')\]]+")


def format_body_for_rich(body: str, *, base_style: str = "") -> Text:
    text = Text()
    last_end = 0
    for match in _URL_PATTERN.finditer(body):
        start, end = match.span()
        if start > last_end:
            text.append(body[last_end:start], style=base_style)
        url = match.group(0).rstrip(".,;:!?")
        trailing = match.group(0)[len(url) :]
        link_style = f"underline cyan link {url}"
        if base_style:
            link_style = f"{base_style} {link_style}"
        text.append(url, style=link_style)
        if trailing:
            text.append(trailing, style=base_style)
        last_end = end
    if last_end < len(body):
        text.append(body[last_end:], style=base_style)
    return text


def _build_errors_table(
    title: str,
    border_style: str,
    rows: list[tuple[str, str, str, str]],
) -> Table:
    table = Table(
        title=f"[{border_style}]{title}[/{border_style}]",
        show_header=True,
        header_style=border_style,
    )
    table.add_column("Row", style="cyan", width=8, justify="right")
    table.add_column("Field", style="yellow", width=15)
    table.add_column("Error Code", style="magenta", width=22)
    table.add_column("Message", style="white")

    for row in rows:
        table.add_row(*row)
    return table


def render_config(console: Console, config: AppConfig) -> None:
    table = Table(
        title="[bold cyan]Application Configuration[/bold cyan]",
        show_header=True,
        header_style="bold magenta",
    )
    table.add_column("Section / Key", style="dim", width=20)
    table.add_column("Property", style="green")
    table.add_column("Value", style="yellow")

    for section_name, section_model in vars(config).items():
        items: Any = (
            section_model.model_dump().items()
            if hasattr(section_model, "model_dump")
            else vars(section_model).items()
        )
        for key, value in items:
            table.add_row(section_name, key, str(value))

    console.print(table)


def render_post_panel(
    console: Console,
    post: Post,
    *,
    title: str | None = None,
    border_style: str = "cyan",
) -> None:
    content = Text()
    content.append(f"ID: {post.id}\n", style="dim")
    content.append(
        f"Created: {post.created_at} | Updated: {post.updated_at}\n", style="dim"
    )
    content.append(f"Origin: {post.origin} | Status: {post.status}\n\n", style="dim")
    content.append_text(format_body_for_rich(post.body))
    console.print(Panel(content, title=title, border_style=border_style))


def render_dry_run_draft(console: Console, generated_content: str) -> None:
    content = format_body_for_rich(generated_content, base_style="dim")
    console.print(Panel(content, title="Generated Draft", border_style="dim"))


def render_import_summary(console: Console, result: Any) -> None:
    summary_text = (
        f"[bold]Valid posts:[/bold] [green]{len(result.posts)}[/green]\n"
        f"[bold]Parsing errors:[/bold] [red]{len(result.parsing_errors)}[/red]\n"
        f"[bold]Mapping errors:[/bold] [red]{len(result.mapping_errors)}[/red]"
    )
    console.print(Panel(summary_text, title="Import Summary", border_style="blue"))


def render_import_errors(console: Console, result: Any) -> None:
    if result.parsing_errors:
        console.print()
        parsing_rows = [err.to_str_tuple() for err in result.parsing_errors]
        console.print(
            _build_errors_table("Parsing Errors", "bold yellow", parsing_rows)
        )

    if result.mapping_errors:
        console.print()
        mapping_rows = [
            (str(map_err.raw_post.row), *field_err.to_str_tuple())
            for map_err in result.mapping_errors
            for field_err in map_err.errors
        ]
        console.print(_build_errors_table("Mapping Errors", "bold red", mapping_rows))


def render_hashtag_clusters(console: Console, clusters: list[TopicCluster]) -> None:
    if not clusters:
        console.print("[yellow]No hashtags found matching the criteria.[/yellow]")
        return

    table = Table(
        title="[bold cyan]Posts Insights (Hashtags)[/bold cyan]",
        show_header=True,
        header_style="bold magenta",
    )
    table.add_column("Hashtag", style="cyan")
    table.add_column("Posts", style="green", justify="right")

    for cluster in clusters:
        table.add_row(cluster.label, str(cluster.count))

    console.print(table)

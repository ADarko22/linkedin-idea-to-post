from io import StringIO

from rich.console import Console

from linkedin_idea_to_post.domain.insights import TopicCluster
from linkedin_idea_to_post.ui.cli.formatting import (
    format_body_for_rich,
    render_dry_run_draft,
    render_hashtag_clusters,
    render_post_panel,
)


def test_format_body_for_rich_preserves_brackets_unicode_and_links() -> None:
    body = "🚀 𝗛𝗼𝗼𝗸 [not-markup]\n\nSee https://example.com/path?a=1."
    rich_text = format_body_for_rich(body)
    assert rich_text.plain == body
    assert any(
        "link https://example.com/path?a=1" in str(span.style)
        for span in rich_text.spans
    )


def test_render_post_panel_and_dry_run_draft_handle_unicode_and_brackets(
    post_factory,
) -> None:
    post = post_factory(body="🚀 𝗛𝗼𝗼𝗸 [/red] https://example.com\n\nSecond paragraph.")
    buffer = StringIO()
    console = Console(file=buffer, force_terminal=False, width=100)

    render_post_panel(console, post, title="Post")
    render_dry_run_draft(console, post.body)

    output = buffer.getvalue()
    assert "🚀 𝗛𝗼𝗼𝗸 [/red] https://example.com" in output
    assert "Second paragraph." in output


def test_render_hashtag_clusters_renders_table_and_empty_message() -> None:
    empty_buf = StringIO()
    empty_console = Console(file=empty_buf, force_terminal=False, width=80)
    render_hashtag_clusters(empty_console, [])
    assert "No hashtags found" in empty_buf.getvalue()

    buf = StringIO()
    console = Console(file=buf, force_terminal=False, width=80)
    render_hashtag_clusters(
        console,
        [
            TopicCluster(key="ai", label="#ai", count=12),
            TopicCluster(key="python", label="#python", count=7),
        ],
    )
    output = buf.getvalue()
    assert "#ai" in output
    assert "12" in output
    assert "#python" in output
    assert "7" in output

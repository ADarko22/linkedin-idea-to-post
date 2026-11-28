from __future__ import annotations

from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import MagicMock

from click.testing import CliRunner

from linkedin_idea_to_post.domain.insights import TopicCluster
from linkedin_idea_to_post.domain.query import ClusterSortField, SortDirection
from linkedin_idea_to_post.ui.cli import app as cli_app


def test_cli_insights_passes_filters_sort_and_pagination(monkeypatch) -> None:
    mock_storage = MagicMock()
    mock_storage.get_hashtag_clusters.return_value = [
        TopicCluster(key="python", label="#python", count=5),
    ]

    @contextmanager
    def fake_ctx(*, offline: bool = False):
        yield SimpleNamespace(post_storage=mock_storage)

    monkeypatch.setattr(cli_app, "_app_context", fake_ctx)

    runner = CliRunner()
    result = runner.invoke(
        cli_app.cli,
        ["insights", "-t", "python", "--sort", "asc", "--limit", "10", "--page", "2"],
    )

    assert result.exit_code == 0
    assert "#python" in result.output
    query = mock_storage.get_hashtag_clusters.call_args.args[0]
    assert query.hashtags.values == ["python"]
    assert query.sort_by == ClusterSortField.COUNT
    assert query.sort_direction == SortDirection.ASC
    assert query.limit == 10
    assert query.page == 2


def test_cli_list_posts_passes_hashtag_and_sort(monkeypatch, post_factory) -> None:
    mock_storage = MagicMock()
    mock_storage.get_all.return_value = [post_factory(body="Hello #ai")]

    @contextmanager
    def fake_ctx(*, offline: bool = False):
        yield SimpleNamespace(post_storage=mock_storage)

    monkeypatch.setattr(cli_app, "_app_context", fake_ctx)

    runner = CliRunner()
    result = runner.invoke(
        cli_app.cli,
        ["list-posts", "-t", "ai", "--sort", "asc", "-n", "5", "-I"],
    )

    assert result.exit_code == 0
    query = mock_storage.get_all.call_args.args[0]
    assert query.hashtags.values == ["ai"]
    assert query.sort_direction == SortDirection.ASC
    assert query.limit == 5


def test_cli_list_posts_and_insights_reject_non_positive_pagination() -> None:
    runner = CliRunner()
    res_list = runner.invoke(
        cli_app.cli, ["list-posts", "--limit", "0", "--no-interactive"]
    )
    assert res_list.exit_code != 0

    res_insights_limit = runner.invoke(cli_app.cli, ["insights", "--limit", "0"])
    assert res_insights_limit.exit_code != 0

    res_insights_page = runner.invoke(cli_app.cli, ["insights", "--page", "0"])
    assert res_insights_page.exit_code != 0

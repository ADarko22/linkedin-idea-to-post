from __future__ import annotations

import os

from nicegui import app, ui

from linkedin_idea_to_post.app_context import AppContext, build_app_context
from linkedin_idea_to_post.ui.gui.config_tab import build_config_tab
from linkedin_idea_to_post.ui.gui.draft_tab import build_draft_tab
from linkedin_idea_to_post.ui.gui.import_tab import build_import_tab
from linkedin_idea_to_post.ui.gui.insights_tab import build_insights_tab
from linkedin_idea_to_post.ui.gui.layout import TabSpec, app_shell
from linkedin_idea_to_post.ui.gui.posts_tab import build_posts_tab

APP_TITLE = "LinkedIn Idea to Post"
APP_ICON = "edit_square"
DEFAULT_PORT = 8080


def _build_ui(ctx: AppContext) -> None:
    app_shell(
        APP_TITLE,
        APP_ICON,
        tabs=(
            TabSpec("Draft", "auto_awesome", lambda: build_draft_tab(ctx)),
            TabSpec("Posts", "article", lambda: build_posts_tab(ctx)),
            TabSpec("Insights", "insights", lambda: build_insights_tab(ctx)),
            TabSpec("Import", "upload_file", lambda: build_import_tab(ctx)),
            TabSpec("Config", "settings", lambda: build_config_tab(ctx)),
        ),
    )


def main() -> None:
    ctx = build_app_context()

    @ui.page("/")
    def index() -> None:
        _build_ui(ctx)

    app.on_shutdown(ctx.close)
    reload = os.getenv("LI2P_DEV_RELOAD", "0") == "1"
    ui.run(
        title=APP_TITLE,
        port=DEFAULT_PORT,
        reload=reload,
        uvicorn_reload_dirs="src",
        show=False,
    )


if __name__ in {"__main__", "__mp_main__"}:
    main()

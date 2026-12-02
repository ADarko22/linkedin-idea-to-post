from __future__ import annotations

import ast
import re
from pathlib import Path

from linkedin_idea_to_post.ui.gui.styles import (
    GLOBAL_CSS,
    LayoutClass,
    Props,
    ThemeColor,
)


def _extract_css_block_vars(css: str, selector: str) -> set[str]:
    match = re.search(rf"{re.escape(selector)}\s*\{{([^}}]*)\}}", css, re.DOTALL)
    assert match is not None, f"Missing CSS block for {selector}"
    return set(re.findall(r"(--li2p-[a-z0-9-]+)\s*:", match.group(1)))


def test_styles_module_does_not_import_nicegui() -> None:
    styles_path = (
        Path(__file__).resolve().parents[4]
        / "src"
        / "linkedin_idea_to_post"
        / "ui"
        / "gui"
        / "styles.py"
    )
    tree = ast.parse(styles_path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert not any(alias.name.startswith("nicegui") for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            assert not node.module.startswith("nicegui")


def test_styles_css_variables_and_tokens() -> None:
    root_vars = _extract_css_block_vars(GLOBAL_CSS, ":root")
    dark_vars = _extract_css_block_vars(GLOBAL_CSS, "body.body--dark")
    referenced_vars = set(re.findall(r"var\((--li2p-[a-z0-9-]+)\)", GLOBAL_CSS))

    assert referenced_vars <= root_vars
    # Every theme-dependent color token defined in :root (excluding font families) exists in dark mode.
    root_theme_vars = {
        name for name in root_vars if not name.startswith("--li2p-font-")
    }
    assert root_theme_vars <= dark_vars

    assert "text-grey-6" not in LayoutClass.FILTER_SECTION_LABEL
    assert "text-grey-6" not in LayoutClass.TABLE_HEADER_LABEL
    assert "text-grey-6" not in LayoutClass.TABLE_SORT_TRIGGER
    assert ".li2p-section-label" in GLOBAL_CSS
    assert ThemeColor.PRIMARY == "primary"
    assert ThemeColor.MUTED == "grey-7"
    assert ThemeColor.NEUTRAL_BADGE == "blue-grey"
    assert Props.DENSE == "dense"
    assert Props.MENU_FIT == "fit"

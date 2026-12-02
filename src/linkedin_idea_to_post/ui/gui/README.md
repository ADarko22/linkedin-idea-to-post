# linkedin-idea-to-post - GUI (`li2p-gui`)

Browser-based [NiceGUI](https://nicegui.io/) interface for drafting posts, inspecting and managing stored posts,
importing CSV archives, and editing application configuration.

## Requirements & Running

Requires Python `>=3.12,<3.14` and `uv` (or an installed `li2p-gui` entry point).

```bash
# Installed via uv tool / pipx
li2p-gui

# Or from a local repo checkout
uv run li2p-gui
```

## Architecture

The `ui/gui` package follows a layered UI architecture with NiceGUI-free pure-Python helper/formatting/token/state
modules so view and component modules avoid inline styling and stay unit-testable:

* `theme.css` & `styles.py` — Standalone theme stylesheet (CSS variables for light/dark themes and `.li2p-*` classes)
  loaded by `styles.py` alongside `ThemeColor`, `Props`, and `LayoutClass` design tokens. `styles.py` has zero `nicegui`
  imports.
* `formatting.py` & `helpers.py` — Pure-Python formatting helpers (status/origin labels, dates, word counts, HTML
  rendering) and UI logic helpers (`PageCursor`, `PostFilterValues`, `apply_unicode_style_to_selection`,
  `find_textarea_js`, `utf16_offset`, `toggle_post_sort`, `run_blocking`). Zero `nicegui` imports.
* `primitives.py` — Semantic styled NiceGUI widget factories (`row`, `column`, `scroll_box`, `heading`, `text`, `icon`,
  `separator`, `pill`, `formatted_text`, `button`, `icon_button`, `badge`, `text_input`, `date_input`, `textarea`,
  `select_input`, `number_input`, `csv_upload`, `checkbox`, `toggle_group`, `hashtag_scroll_column`, `expansion`,
  `cluster_grid`, `cluster_card`).
* `layout.py` — Structural containers, shells, and reusable chrome (`app_shell` with fixed `100vh` viewport and
  light/dark theme toggle, `TabSpec`, `page_container`, `split_workspace`, `panel_card`, `titled_card_panel`,
  `key_value_card`, `modal_dialog`, `modal_header` / `ModalHeader`, `status_banner`, `warning_expansion`,
  `search_results_panel`, `filter_menu`, `pagination_bar` / `PaginationBar`, `run_with_disabled`).
* Reusable feature widgets:
    * `post_cards.py` — `post_pill`, `post_summary_card`, `context_post_card`, `expandable_post_card`,
      `search_result_card`, `topic_cluster_card`, and `render_post_list`.
    * `post_modals.py` — `PostReaderModal` and `ManagedPostModal` (using `layout.modal_header` and `editor_toolbar`).
    * `post_filters.py` & `hashtag_dropdown.py` — `PostFilterMenuButton`, `PostTableHeader`, and
      `HashtagDropdownFilter`.
    * `editor_toolbar.py` — `formatting_toolbar` (Unicode Bold/Italic selection toggles and copy action).
* `*_state.py` (`posts_state.py`, `hashtag_picker_state.py`, `insights_state.py`, `draft_context_state.py`,
  `draft_history_state.py`, `import_state.py`, `config_state.py`) — NiceGUI-free state and transition logic covered by
  unit tests under `tests/unit/ui/gui/`.
* `*_tab.py` & `draft_context_dialog.py` & `app.py` — Thin declarative NiceGUI views and the top-level shell.

## Features & Tabs

The header navbar uses icon-only tabs with hover labels in the following order:

* **Draft**: Fixed-height 2-column workspace (`Idea` and `Draft`). Enter an idea, search/inspect matching posts (with
  word count metadata) and curate **Voice** (style/length tuned) and **Knowledge** (stance-annotated) context items via
  `DraftContextDialog`, generate a draft, apply LinkedIn-native Unicode Bold/Italic formatting to selected text or copy
  to clipboard via the draft toolbar, and navigate the last `N` drafts (with their saved context restored on selection;
  configured via `[drafting].draft_history_limit`, default `10`).
* **Posts**: Reactive search, right-aligned `HashtagDropdownFilter` (debounced prefix DB search, paginated loading,
  `OR`/`AND` match toggle, and in-menu deselect-all icon), column sorting (`Words`, `Created Date`) and filtering
  (`Origin`, `Status`, `Created Date`) via `PostTableHeader`, concise single-line post rows with word count metadata
  inside a fixed-height scrollable panel, bottom icon pagination, and post inspection/editing/deleting/copying (with
  clickable links and Unicode Bold/Italic toolbar) via `ManagedPostModal`.
* **Insights**: Full-viewport, icon-driven topic cluster space with a cluster mode selector (currently **Hashtags**,
  with **Semantic** planned), popup `PostFilterMenuButton` (`Origin`, `Status`, `Date From/To`) that dynamically updates
  cluster counts and post lists, and sort direction toggle. Displays paginated circular `topic_cluster_card` bubbles;
  clicking a cluster opens its paginated posts modal where each post opens `ManagedPostModal`.
* **Import**: 2-column workspace for importing historical posts from CSV files into the local archive and viewing import
  summaries/warnings.
* **Config**: 2-column workspace for viewing active settings (with secret masking toggle), validating and editing TOML,
  and **Save** changes to reload `AppContext` live.
* **Light / Dark Theme**: Toggle between low-contrast pastel light and dark palettes from the header theme button.

from __future__ import annotations

COLOR_PRIMARY = "#6B7FA6"
COLOR_SECONDARY = "#5E9B92"
COLOR_ACCENT = "#7C93B8"
COLOR_POSITIVE = "#6FA38D"
COLOR_WARNING = "#C9A56B"
COLOR_NEGATIVE = "#C47D82"


class ThemeColor:
    """Semantic Quasar theme color names used across GUI widgets."""

    PRIMARY = "primary"
    SECONDARY = "secondary"
    POSITIVE = "positive"
    WARNING = "warning"
    NEGATIVE = "negative"
    MUTED = "grey-7"
    SUBTLE = "grey-6"
    NEUTRAL_BADGE = "blue-grey"


GLOBAL_CSS = """
:root {
  --li2p-font-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  --li2p-font-mono: 'JetBrains Mono', 'SFMono-Regular', Menlo, Consolas, monospace;
  --li2p-bg: #F7F8FA;
  --li2p-surface: rgba(255, 255, 255, 0.92);
  --li2p-surface-subtle: rgba(107, 127, 166, 0.045);
  --li2p-border: rgba(39, 39, 42, 0.09);
  --li2p-border-strong: rgba(39, 39, 42, 0.18);
  --li2p-border-hover: rgba(107, 127, 166, 0.28);
  --li2p-text: #27272A;
  --li2p-text-secondary: #52525B;
  --li2p-text-muted: #8E8E98;
  --li2p-link: #6B7FA6;
  --li2p-hover: rgba(107, 127, 166, 0.06);
  --li2p-accent-manual-bg: rgba(94, 155, 146, 0.06);
  --li2p-accent-manual-border: rgba(94, 155, 146, 0.55);
  --li2p-pill-pub-text: #4D8278;
  --li2p-pill-pub-border: rgba(94, 155, 146, 0.28);
  --li2p-pill-pub-bg: rgba(94, 155, 146, 0.09);
  --li2p-pill-draft-text: #A6824B;
  --li2p-pill-draft-border: rgba(201, 165, 107, 0.30);
  --li2p-pill-draft-bg: rgba(201, 165, 107, 0.10);
  --li2p-btn-soft-bg: rgba(107, 127, 166, 0.12);
  --li2p-btn-soft-hover: rgba(107, 127, 166, 0.20);
  --li2p-btn-soft-pos-bg: rgba(111, 163, 141, 0.14);
  --li2p-btn-soft-pos-hover: rgba(111, 163, 141, 0.22);
  --li2p-banner-bg: rgba(111, 163, 141, 0.10);
  --li2p-banner-border: rgba(111, 163, 141, 0.26);
  --li2p-banner-text: #3F6E5B;
  --li2p-warn-bg: rgba(201, 165, 107, 0.09);
  --li2p-warn-border: rgba(201, 165, 107, 0.25);
}

body.body--dark {
  --li2p-bg: #101216;
  --li2p-surface: rgba(23, 26, 32, 0.92);
  --li2p-surface-subtle: rgba(255, 255, 255, 0.03);
  --li2p-border: rgba(255, 255, 255, 0.08);
  --li2p-border-strong: rgba(255, 255, 255, 0.18);
  --li2p-border-hover: rgba(124, 147, 184, 0.28);
  --li2p-text: #E4E4E7;
  --li2p-text-secondary: #B4B4BC;
  --li2p-text-muted: #7E7E8A;
  --li2p-link: #8CA0C9;
  --li2p-hover: rgba(255, 255, 255, 0.04);
  --li2p-accent-manual-bg: rgba(94, 155, 146, 0.09);
  --li2p-accent-manual-border: rgba(94, 155, 146, 0.55);
  --li2p-pill-pub-text: #8EC2B8;
  --li2p-pill-pub-border: rgba(94, 155, 146, 0.34);
  --li2p-pill-pub-bg: rgba(94, 155, 146, 0.14);
  --li2p-pill-draft-text: #D8B77E;
  --li2p-pill-draft-border: rgba(201, 165, 107, 0.34);
  --li2p-pill-draft-bg: rgba(201, 165, 107, 0.14);
  --li2p-btn-soft-bg: rgba(107, 127, 166, 0.18);
  --li2p-btn-soft-hover: rgba(107, 127, 166, 0.28);
  --li2p-btn-soft-pos-bg: rgba(111, 163, 141, 0.18);
  --li2p-btn-soft-pos-hover: rgba(111, 163, 141, 0.28);
  --li2p-banner-bg: rgba(111, 163, 141, 0.10);
  --li2p-banner-border: rgba(111, 163, 141, 0.24);
  --li2p-banner-text: #A7D7C5;
  --li2p-warn-bg: rgba(201, 165, 107, 0.08);
  --li2p-warn-border: rgba(201, 165, 107, 0.22);
}

body {
  font-family: var(--li2p-font-sans);
  background-color: var(--li2p-bg) !important;
  color: var(--li2p-text) !important;
  font-size: 13px;
  font-weight: 300;
  line-height: 1.5;
  -webkit-font-smoothing: antialiased;
  overflow: hidden;
}

.nicegui-content {
  padding: 0 !important;
  margin: 0 !important;
  gap: 0 !important;
  height: 100vh !important;
  width: 100vw !important;
  overflow: hidden !important;
}

.li2p-tab-panels .q-panel,
.li2p-tab-panels .q-tab-panel {
  height: 100% !important;
  overflow: hidden !important;
}
.li2p-tab-panels .q-tab-panel {
  display: flex !important;
  flex-direction: column !important;
}
.q-separator {
  flex-shrink: 0 !important;
}
.q-scrollarea__content {
  width: 100% !important;
  min-width: 0 !important;
}

.li2p-header {
  background: var(--li2p-surface) !important;
  color: var(--li2p-text) !important;
  border-bottom: 1px solid var(--li2p-border);
}
.li2p-header .q-tab {
  min-height: 44px;
  min-width: 44px;
  padding: 0 10px;
  opacity: 0.62;
  transition: opacity 0.15s ease;
}
.li2p-header .q-tab--active,
.li2p-header .q-tab:hover {
  opacity: 1;
}
.li2p-header .q-tab__label {
  display: none;
}
.li2p-header .q-tab__icon {
  font-size: 18px;
  margin: 0;
}

.li2p-surface {
  background: var(--li2p-surface) !important;
  color: var(--li2p-text) !important;
  border: 1px solid var(--li2p-border);
  border-radius: 6px;
  box-shadow: none !important;
}

.li2p-card-fill {
  display: flex !important;
  flex-direction: column !important;
  min-height: 0 !important;
}

.li2p-row-item {
  background: var(--li2p-surface) !important;
  color: var(--li2p-text) !important;
  border: 1px solid var(--li2p-border);
  border-radius: 6px;
  box-shadow: none !important;
  transition: border-color 0.12s ease, background-color 0.12s ease;
}
.li2p-row-item:hover {
  border-color: var(--li2p-border-hover);
  background: var(--li2p-hover) !important;
}

.li2p-subtle-box {
  background: var(--li2p-surface-subtle) !important;
  border: 1px solid var(--li2p-border);
  border-radius: 6px;
}
.li2p-table-header {
  background: var(--li2p-surface-subtle);
  border: 1px solid var(--li2p-border);
  border-radius: 6px;
}
.li2p-table-sort {
  cursor: pointer;
  user-select: none;
  transition: color 0.12s ease;
}
.li2p-table-sort:hover {
  color: var(--li2p-text) !important;
}

.li2p-accent-manual {
  border-left: 2px solid var(--li2p-accent-manual-border) !important;
  background: var(--li2p-accent-manual-bg) !important;
}
.li2p-accent-suggested {
  border-left: 2px solid var(--li2p-border-hover) !important;
}

.li2p-heading-1 {
  font-size: 14px;
  font-weight: 500;
  color: var(--li2p-text);
  letter-spacing: -0.01em;
}
.li2p-heading-2 {
  font-size: 13px;
  font-weight: 500;
  color: var(--li2p-text);
}
.li2p-section-label {
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--li2p-text-muted);
}
.li2p-text-body {
  font-size: 13px;
  font-weight: 300;
  color: var(--li2p-text);
}
.li2p-text-prose {
  font-size: 13.5px;
  font-weight: 300;
  line-height: 1.65;
  color: var(--li2p-text-secondary);
}
.li2p-text-preview {
  font-size: 13px;
  font-weight: 400;
  color: var(--li2p-text);
}
.li2p-text-muted {
  font-size: 12px;
  font-weight: 300;
  color: var(--li2p-text-muted);
}
.li2p-text-mono {
  font-family: var(--li2p-font-mono);
  font-size: 11.5px;
  font-weight: 300;
  color: var(--li2p-text-muted);
}
.li2p-text-date {
  font-family: var(--li2p-font-mono);
  font-size: 11.5px;
  font-weight: 400;
  font-variant-numeric: tabular-nums;
  color: var(--li2p-text-secondary);
  white-space: nowrap;
}
.li2p-pill {
  font-size: 11px;
  font-weight: 400;
  padding: 1px 7px;
  border-radius: 999px;
  border: 1px solid var(--li2p-border);
  background: var(--li2p-surface-subtle);
  color: var(--li2p-text-muted);
  white-space: nowrap;
}
.li2p-pill-words {
  font-family: var(--li2p-font-mono);
  font-size: 11px;
  font-weight: 500;
  font-variant-numeric: tabular-nums;
  color: var(--li2p-text);
  border-color: var(--li2p-border-strong);
  background: var(--li2p-surface-subtle);
}
.li2p-pill-published {
  color: var(--li2p-pill-pub-text);
  border-color: var(--li2p-pill-pub-border);
  background: var(--li2p-pill-pub-bg);
}
.li2p-pill-draft {
  color: var(--li2p-pill-draft-text);
  border-color: var(--li2p-pill-draft-border);
  background: var(--li2p-pill-draft-bg);
}
.q-btn {
  border-radius: 7px !important;
  font-weight: 400 !important;
  letter-spacing: 0.01em;
  transition: background-color 0.15s ease, border-color 0.15s ease, opacity 0.15s ease;
}
.q-btn--outline {
  border-color: var(--li2p-border) !important;
}
.li2p-btn-soft {
  background: var(--li2p-btn-soft-bg) !important;
  color: var(--li2p-text) !important;
}
.li2p-btn-soft:hover {
  background: var(--li2p-btn-soft-hover) !important;
}
.li2p-btn-soft-positive {
  background: var(--li2p-btn-soft-pos-bg) !important;
  color: var(--li2p-banner-text) !important;
}
.li2p-btn-soft-positive:hover {
  background: var(--li2p-btn-soft-pos-hover) !important;
}
.li2p-hover-btn .block {
  max-width: 0;
  opacity: 0;
  overflow: hidden;
  white-space: nowrap;
  margin-left: 0;
  transition: max-width 0.18s ease, opacity 0.15s ease, margin-left 0.18s ease;
}
.li2p-hover-btn:hover .block,
.li2p-hover-btn:focus-visible .block {
    max-width: 120px;
    opacity: 1;
    margin-left: 6px;
}
.li2p-kv-row {
  border-bottom: 1px solid var(--li2p-border);
}
.li2p-banner-success {
  background: var(--li2p-banner-bg) !important;
  border: 1px solid var(--li2p-banner-border);
  color: var(--li2p-banner-text) !important;
  border-radius: 6px;
}
.li2p-warn-box {
  background: var(--li2p-warn-bg) !important;
  border: 1px solid var(--li2p-warn-border);
  border-radius: 6px;
}

.li2p-toml-editor .q-field__inner,
.li2p-toml-editor .q-field__control,
.li2p-toml-editor .q-field__control-container,
.li2p-toml-editor textarea {
  height: 100% !important;
}
.li2p-toml-editor textarea {
  overflow-y: auto !important;
  font-family: var(--li2p-font-mono);
  font-size: 12px;
  line-height: 1.5;
}
.li2p-fill-textarea .q-field__inner,
.li2p-fill-textarea .q-field__control,
.li2p-fill-textarea .q-field__control-container,
.li2p-fill-textarea textarea {
  height: 100% !important;
}
.li2p-fill-textarea textarea {
  overflow-y: auto !important;
  resize: none !important;
  font-size: 13.5px;
  line-height: 1.6;
}
.li2p-link {
  color: var(--li2p-link);
  text-decoration: underline;
  text-underline-offset: 2px;
}
.li2p-link:hover {
  opacity: 0.8;
}
.li2p-select-compact .q-field__control,
.li2p-select-compact .q-field__marginal {
  min-height: 28px !important;
  height: 28px !important;
}
.li2p-select-compact .q-field__native {
  min-height: 28px !important;
  padding-top: 0 !important;
  padding-bottom: 0 !important;
  font-size: 12px !important;
}
.li2p-cluster-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 5px;
  width: 88px;
  padding: 4px;
  cursor: pointer;
  user-select: none;
}
.li2p-cluster-circle {
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 9999px;
  background: var(--li2p-surface-subtle);
  border: 1.5px solid var(--li2p-border-strong);
  color: var(--li2p-text);
  font-weight: 600;
  transition: transform 0.14s ease, border-color 0.14s ease, background-color 0.14s ease;
}
.li2p-cluster-card:hover .li2p-cluster-circle {
  transform: translateY(-2px);
  border-color: var(--q-primary);
}
.li2p-cluster-circle-active {
  border: 2px solid var(--q-primary);
  background: var(--li2p-btn-soft-bg);
}
.li2p-cluster-sm {
  width: 50px;
  height: 50px;
  font-size: 13px;
}
.li2p-cluster-md {
  width: 62px;
  height: 62px;
  font-size: 15px;
}
.li2p-cluster-lg {
  width: 74px;
  height: 74px;
  font-size: 17px;
}
.li2p-cluster-label {
  font-size: 11px;
  color: var(--li2p-text-muted);
  max-width: 86px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  text-align: center;
}
/* Fixed height prevents q-menu flex collapse and search-typing resize jitter */
.li2p-hashtag-scroll {
  height: 220px;
  overflow-y: auto;
  overflow-x: hidden;
}
"""


class Props:
    DENSE = "dense"
    ROUND = "round"
    NO_CAPS = "no-caps"
    FLAT = "flat"
    OUTLINE = "outline"
    OUTLINED = "outlined"
    UNELEVATED = "unelevated"
    CLEARABLE = "clearable"
    STACK_LABEL = "stack-label"
    TYPE_DATE = "type=date"
    AUTOGROW = "autogrow"
    USE_CHIPS = "use-chips"
    OPTIONS_DENSE = "options-dense"
    FLAT_DENSE = "flat dense"
    OUTLINED_DENSE = "outlined dense"
    OUTLINE_DENSE = "outline dense"
    TABS_HEADER = "dense no-caps active-color=primary indicator-color=primary"
    CSV_UPLOAD = "accept=.csv flat bordered"
    TOGGLE_SOFT = "dense unelevated no-caps size=sm"
    MENU_FIT = "fit"
    MENU_NO_FOCUS = "no-focus no-refocus"


class LayoutClass:
    APP_SHELL_COL = "w-full h-screen flex flex-col overflow-hidden gap-0"
    APP_HEADER = "li2p-header w-full shrink-0"
    APP_HEADER_INNER = (
        "w-full max-w-5xl mx-auto px-4 h-12 no-wrap items-center justify-between"
    )
    APP_TITLE = "text-[14px] font-medium tracking-tight whitespace-nowrap"
    APP_TAB_BAR = "h-12"
    APP_TAB_PANELS = (
        "li2p-tab-panels w-full flex-1 min-h-0 bg-transparent q-pa-none overflow-hidden"
    )
    PANEL_FIXED = "w-full h-full px-4 py-2.5 flex flex-col min-h-0 overflow-hidden"

    PAGE_FLUID_FILL = "w-full max-w-5xl mx-auto h-full flex flex-col min-h-0 gap-2"
    SPLIT_EQUAL = "w-full grid grid-cols-1 lg:grid-cols-2 gap-3 flex-1 min-h-0"
    SPLIT_2_3 = "w-full grid grid-cols-1 lg:grid-cols-[5fr_7fr] gap-3 flex-1 min-h-0"

    CARD_MD = "li2p-surface w-full px-3.5 py-2.5 gap-2"
    CARD_SM = "li2p-surface w-full shrink-0 px-3 py-2 gap-1.5"
    CARD_INTERACTIVE = "li2p-row-item w-full shrink-0 px-3 py-1.5 cursor-pointer"
    CARD_FILL = "li2p-surface li2p-card-fill w-full h-full flex-1 min-h-0 px-3.5 py-2.5 overflow-hidden gap-2"
    CARD_COMPACT_ITEM = "li2p-surface w-full shrink-0 px-2.5 py-1.5 overflow-x-hidden"

    MODAL_WIDTHS: dict[str, str] = {
        "md": "li2p-surface w-full max-w-2xl p-4 gap-2.5 overflow-x-hidden",
        "lg": "li2p-surface w-full max-w-3xl p-4 gap-2.5 overflow-x-hidden",
        "xl": "li2p-surface w-full max-w-5xl p-4 gap-2.5 overflow-x-hidden",
    }

    BANNER_SUCCESS = (
        "li2p-banner-success w-full items-center justify-between px-3 py-1.5"
    )
    WARNING_EXPANSION = "li2p-warn-box w-full"
    SEARCH_PANEL = "li2p-subtle-box w-full p-2 gap-1"
    SEARCH_BOX = "w-full max-h-52 overflow-y-auto gap-1 pr-1"

    KV_TITLE = "text-[11px] font-semibold uppercase tracking-wider text-primary mb-0.5"
    KV_ROW = "li2p-kv-row w-full items-baseline justify-between gap-2 py-1"
    KV_KEY = "li2p-text-mono shrink-0"
    KV_VAL = "li2p-text-body font-medium text-right break-all"

    SCROLL_HEIGHTS: dict[str, str] = {
        "sm": "w-full h-64 min-h-40 li2p-subtle-box p-2.5 overflow-x-hidden",
        "md": "w-full h-72 min-h-48 li2p-subtle-box p-2.5 overflow-x-hidden",
        "lg": "w-full flex-1 min-h-0 li2p-subtle-box p-2.5 overflow-x-hidden",
        "xl": "w-full h-[64vh] min-h-72 li2p-subtle-box p-2.5 overflow-x-hidden",
        "fill": "w-full flex-1 min-h-0 overflow-x-hidden",
    }
    SCROLL_COLUMN = (
        "w-full flex-1 min-h-0 overflow-y-auto overflow-x-hidden gap-1.5 pr-1"
    )

    TEXT_HEADING_1 = "li2p-heading-1"
    TEXT_HEADING_2 = "li2p-heading-2"
    TEXT_BODY = "li2p-text-body"
    TEXT_MUTED = "li2p-text-muted"
    TEXT_MONO = "li2p-text-mono"
    TEXT_DATE = "li2p-text-date"
    TEXT_TAGS = "text-[12px] text-primary whitespace-normal break-words"
    TEXT_ERROR = "text-[12px] text-negative"
    TEXT_EMPTY = "li2p-text-muted text-center w-full py-8"
    TEXT_PROSE = "li2p-text-prose whitespace-pre-line break-words"
    TEXT_PREVIEW = "li2p-text-preview truncate"
    TEXT_PREVIEW_WRAP = "li2p-text-preview whitespace-normal overflow-visible"
    TOML_EDITOR = "w-full flex-1 min-h-0 li2p-toml-editor"
    FILL_TEXTAREA = "w-full flex-1 min-h-0 li2p-fill-textarea"
    EDITOR_HEIGHTS: dict[str, str] = {
        "sm": "w-full h-64 min-h-40 li2p-fill-textarea",
        "md": "w-full h-72 min-h-48 li2p-fill-textarea",
        "lg": "w-full h-80 min-h-56 li2p-fill-textarea",
        "xl": "w-full h-[64vh] min-h-72 li2p-fill-textarea",
    }
    CHECKBOX_COMPACT = "shrink-0 mt-0.5"
    EXPANSION_GROW = "col min-w-[200px]"

    GAP_CLASSES: dict[str, str] = {
        "xs": "gap-1",
        "sm": "gap-1.5",
        "md": "gap-2.5",
        "lg": "gap-3.5",
    }
    SELECT_COMPACT = "li2p-select-compact"
    SELECT_WIDTHS: dict[str, str] = {
        "auto": "",
        "xs": "w-28 shrink-0",
        "sm": "w-32 shrink-0",
        "md": "w-40 shrink-0",
        "col": "min-w-36 col",
        "grow": "flex-1 min-w-0",
    }
    CLUSTER_GRID = (
        "w-full flex flex-wrap items-center justify-center content-center gap-5 py-4"
    )
    CLUSTER_CARD = "li2p-cluster-card"
    CLUSTER_CIRCLE = "li2p-cluster-circle"
    CLUSTER_CIRCLE_ACTIVE = "li2p-cluster-circle li2p-cluster-circle-active"
    CLUSTER_SIZES: dict[str, str] = {
        "sm": "li2p-cluster-sm",
        "md": "li2p-cluster-md",
        "lg": "li2p-cluster-lg",
    }
    CLUSTER_LABEL = "li2p-cluster-label"
    ACCENT_MANUAL = "li2p-accent-manual"
    ACCENT_SUGGESTED = "li2p-accent-suggested"
    FULL_WIDTH = "w-full"
    FLEX_WRAP = "flex-wrap"
    FLEX_NOWRAP = "flex-nowrap"
    SHRINK_0 = "shrink-0"
    GROW_COL = "col min-w-0"
    GROW_FLEX = "flex-1 min-w-0"
    CLICKABLE_PRIMARY = "cursor-pointer hover:text-primary"
    CURSOR_POINTER = "cursor-pointer"
    BREAK_ALL = "break-all"
    BTN_SOFT = "li2p-btn-soft"
    BTN_SOFT_POSITIVE = "li2p-btn-soft-positive"
    BTN_HOVER = "li2p-hover-btn"
    MODAL_HEADER_LEFT = "items-center gap-2 min-w-0"
    TOGGLE_SOFT = "li2p-btn-soft"
    FILTER_MENU_CARD = "li2p-surface w-80 max-w-[92vw] p-3.5 gap-3"
    FILTER_MENU_SM = "li2p-surface w-64 max-w-[90vw] p-3 gap-2.5"
    FILTER_MENU_DROPDOWN = "li2p-surface w-72 max-w-[92vw] p-2.5 gap-2"
    FILTER_SECTION_LABEL = "li2p-section-label"
    FILTER_CHECKBOX_GROUP = "w-full flex flex-wrap gap-x-3 gap-y-1"
    FILTER_DATE_GRID = "w-full grid grid-cols-2 gap-2"
    HASHTAG_SCROLL_LIST = "li2p-hashtag-scroll w-full gap-1 pr-1"
    TABLE_HEADER = "li2p-table-header w-full px-3 py-1.5 shrink-0"
    TABLE_HEADER_LABEL = "li2p-section-label"
    TABLE_SORT_TRIGGER = (
        "li2p-table-sort li2p-section-label inline-flex items-center gap-0.5"
    )
    POST_COL_SELECT = "w-6 flex justify-center shrink-0"
    POST_COL_WORDS = "w-16 flex items-center justify-end gap-0.5 shrink-0"
    POST_COL_DATE = "w-28 flex items-center justify-end gap-0.5 shrink-0"
    POST_COL_STATUS = "w-32 flex items-center justify-end gap-0.5 shrink-0"
    NUMBER_WIDTHS: dict[str, str] = {
        "xs": "w-24 shrink-0",
        "sm": "w-28 shrink-0",
        "md": "w-32 shrink-0",
    }

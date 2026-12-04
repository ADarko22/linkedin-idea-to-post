from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from linkedin_idea_to_post.config import AppConfig, DraftingSettings
from linkedin_idea_to_post.domain.drafting import (
    DraftContext,
    KnowledgeSelection,
    KnowledgeStance,
    VoiceSelection,
    VoiceTuning,
)
from linkedin_idea_to_post.domain.post import Post, PostOrigin, PostStatus
from linkedin_idea_to_post.ui.gui.draft_context_state import (
    DraftContextState,
    filter_search_matches,
)


def _make_post(
    idx: int, *, body: str = "Post body", hashtags: set[str] | None = None
) -> Post:
    return Post(
        id=UUID(int=idx),
        url=None,
        body=body,
        hashtags=hashtags if hashtags is not None else set(),
        origin=PostOrigin.HUMAN,
        status=PostStatus.PUBLISHED,
        created_at=datetime(2026, 3, 15, 14, 30, tzinfo=UTC),
        updated_at=datetime(2026, 3, 15, 14, 30, tzinfo=UTC),
    )


def test_draft_context_state_manual_add_and_limits() -> None:
    state = DraftContextState(voice_limit=1, knowledge_limit=1)
    p1, p2 = _make_post(1), _make_post(2)

    assert state.add_manual(p1, "voice") is True
    assert state.selected_count("voice") == 1
    assert state.add_manual(p2, "voice") is False
    assert state.selected_count("voice") == 1
    assert len(state.voice) == 2

    # Cannot toggle second item while limit is reached
    assert state.toggle_selection(state.voice[1], True) is False
    # Removing first frees a slot
    state.remove_item(state.voice[0])
    assert state.toggle_selection(state.voice[0], True) is True


def test_draft_context_state_merge_auto_preserves_manual_and_fills_slots() -> None:
    state = DraftContextState(voice_limit=2, knowledge_limit=1)
    manual_post = _make_post(1, body="Manual")
    auto_1 = _make_post(2, body="Auto 1")
    auto_2 = _make_post(3, body="Auto 2")

    state.add_manual(manual_post, "voice")
    ctx = DraftContext(
        relevant_posts={
            manual_post.id: manual_post,
            auto_1.id: auto_1,
            auto_2.id: auto_2,
        },
        voice_selections=[
            VoiceSelection(post_id=manual_post.id, tuning=VoiceTuning.PUNCHY_HOOK_ONLY),
            VoiceSelection(post_id=auto_1.id, tuning=VoiceTuning.MORE_CONCISE),
            VoiceSelection(post_id=auto_2.id, tuning=VoiceTuning.MATCH_STYLE),
        ],
        knowledge_selections=[
            KnowledgeSelection(post_id=auto_1.id, stance=KnowledgeStance.SUPPORTIVE),
        ],
    )

    state.merge_auto(ctx)
    assert [x.post.id for x in state.voice] == [manual_post.id, auto_1.id, auto_2.id]
    assert [x.selected for x in state.voice] == [True, True, False]
    assert state.voice[1].tuning == VoiceTuning.MORE_CONCISE
    assert len(state.knowledge) == 1
    assert state.knowledge[0].stance == KnowledgeStance.SUPPORTIVE

    built = state.build_draft_context(target_word_count=250)
    assert built.target_word_count == 250
    assert [s.post_id for s in built.voice_selections] == [manual_post.id, auto_1.id]


def test_draft_context_state_restore_context() -> None:
    state = DraftContextState(voice_limit=2, knowledge_limit=2)
    p1 = _make_post(1, body="Voice 1")
    p2 = _make_post(2, body="Knowledge 2")
    ctx = DraftContext(
        relevant_posts={p1.id: p1, p2.id: p2},
        voice_selections=[
            VoiceSelection(post_id=p1.id, tuning=VoiceTuning.MORE_CONCISE)
        ],
        knowledge_selections=[
            KnowledgeSelection(post_id=p2.id, stance=KnowledgeStance.CONTRARY)
        ],
        target_word_count=150,
    )

    state.restore_context(ctx)
    assert [x.post.id for x in state.voice] == [p1.id]
    assert state.voice[0].tuning == VoiceTuning.MORE_CONCISE
    assert [x.post.id for x in state.knowledge] == [p2.id]
    assert state.knowledge[0].stance == KnowledgeStance.CONTRARY


def test_draft_context_state_restore_context_respects_lowered_limits() -> None:
    p1, p2, p3, p4 = _make_post(1), _make_post(2), _make_post(3), _make_post(4)
    older_ctx = DraftContext(
        relevant_posts={p1.id: p1, p2.id: p2, p3.id: p3, p4.id: p4},
        voice_selections=[
            VoiceSelection(post_id=p1.id, tuning=VoiceTuning.MATCH_STYLE),
            VoiceSelection(post_id=p2.id, tuning=VoiceTuning.MORE_CONCISE),
        ],
        knowledge_selections=[
            KnowledgeSelection(post_id=p3.id, stance=KnowledgeStance.SUPPORTIVE),
            KnowledgeSelection(post_id=p4.id, stance=KnowledgeStance.CONTRARY),
        ],
    )
    state = DraftContextState(voice_limit=1, knowledge_limit=0)

    state.restore_context(older_ctx)

    assert [x.selected for x in state.voice] == [True, False]
    assert [x.selected for x in state.knowledge] == [False, False]


def test_filter_search_matches() -> None:
    p1 = _make_post(1, body="Testing nicegui", hashtags={"ui"})
    p2 = _make_post(2, body="Other", hashtags={"python"})
    assert filter_search_matches([p1, p2], "python") == [p2]
    assert filter_search_matches([p1, p2], "") == []


def test_draft_context_state_sync_config_raises_limits_preserving_items() -> None:
    state = DraftContextState(voice_limit=1, knowledge_limit=1)
    p1, p2, p3 = _make_post(1), _make_post(2), _make_post(3)
    assert state.add_manual(p1, "voice") is True
    assert state.add_manual(p2, "voice") is False
    assert state.add_manual(p3, "knowledge") is True

    cfg = AppConfig(
        drafting=DraftingSettings(voice_examples_count=3, knowledge_examples_count=2)
    )
    state.sync_config(cfg)

    assert state.voice_limit == 3
    assert state.knowledge_limit == 2
    assert [x.post.id for x in state.voice] == [p1.id, p2.id]
    assert [x.selected for x in state.voice] == [True, False]
    assert [x.post.id for x in state.knowledge] == [p3.id]
    assert [x.selected for x in state.knowledge] == [True]
    # Raised limit now allows selecting the previously unselected item
    assert state.toggle_selection(state.voice[1], True) is True


def test_draft_context_state_sync_config_lowers_limits_unchecking_from_tail() -> None:
    state = DraftContextState(voice_limit=4, knowledge_limit=2)
    v1, v2, v3, v4 = _make_post(1), _make_post(2), _make_post(3), _make_post(4)
    k1, k2 = _make_post(5), _make_post(6)
    for post in (v1, v2, v3, v4):
        state.add_manual(post, "voice")
    state.toggle_selection(state.voice[1], False)  # [True, False, True, True]
    for post in (k1, k2):
        state.add_manual(post, "knowledge")

    cfg = AppConfig(
        drafting=DraftingSettings(voice_examples_count=2, knowledge_examples_count=0)
    )
    state.sync_config(cfg)

    assert state.voice_limit == 2
    assert state.knowledge_limit == 0
    assert [x.post.id for x in state.voice] == [v1.id, v2.id, v3.id, v4.id]
    assert [x.selected for x in state.voice] == [True, False, True, False]
    assert [x.post.id for x in state.knowledge] == [k1.id, k2.id]
    assert [x.selected for x in state.knowledge] == [False, False]

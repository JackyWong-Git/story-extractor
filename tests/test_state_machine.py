import pytest

from app.services.state_machine import (
    Stage,
    TRANSITIONS,
    is_valid_transition,
    resolve_stage,
)


class TestStageEnum:
    def test_all_stages_exist(self):
        assert len(Stage) == 8
        assert Stage.ONBOARDING == "ONBOARDING"
        assert Stage.DONE == "DONE"

    def test_stages_have_unique_values(self):
        values = [s.value for s in Stage]
        assert len(values) == len(set(values))


class TestTransitions:
    @pytest.mark.parametrize(
        "current,target,expected",
        [
            (Stage.ONBOARDING, Stage.MATERIAL, True),
            (Stage.MATERIAL, Stage.EVENT_LINE, True),
            (Stage.EVENT_LINE, Stage.EMOTION_LINE, True),
            (Stage.EMOTION_LINE, Stage.THOUGHT_LINE, True),
            (Stage.THOUGHT_LINE, Stage.OUTLINE, True),
            (Stage.OUTLINE, Stage.POLISH, True),
            (Stage.OUTLINE, Stage.DONE, True),
            (Stage.POLISH, Stage.DONE, True),
        ],
    )
    def test_valid_transitions(self, current, target, expected):
        assert is_valid_transition(current, target) == expected

    @pytest.mark.parametrize(
        "current,target",
        [
            (Stage.ONBOARDING, Stage.DONE),
            (Stage.DONE, Stage.ONBOARDING),
            (Stage.EVENT_LINE, Stage.ONBOARDING),
            (Stage.MATERIAL, Stage.MATERIAL),
            (Stage.OUTLINE, Stage.ONBOARDING),
        ],
    )
    def test_invalid_transitions(self, current, target):
        assert is_valid_transition(current, target) == False

    def test_done_has_no_exits(self):
        assert TRANSITIONS[Stage.DONE] == []

    def test_onboarding_only_goes_to_material(self):
        assert TRANSITIONS[Stage.ONBOARDING] == [Stage.MATERIAL]


class TestResolveStage:
    def test_resolves_uppercase(self):
        assert resolve_stage("ONBOARDING") == Stage.ONBOARDING

    def test_resolves_lowercase(self):
        assert resolve_stage("onboarding") == Stage.ONBOARDING

    def test_resolves_mixed_case(self):
        assert resolve_stage("Event_Line") == Stage.EVENT_LINE

    def test_returns_none_for_invalid(self):
        assert resolve_stage("nonexistent") is None

    def test_strips_quotes(self):
        assert resolve_stage('"MATERIAL"') == Stage.MATERIAL

    def test_strips_whitespace_and_newline(self):
        assert resolve_stage("  DONE\n") == Stage.DONE

    def test_handles_extra_text(self):
        assert resolve_stage("Stage: MATERIAL") == Stage.MATERIAL

    def test_returns_none_for_empty(self):
        assert resolve_stage("") is None

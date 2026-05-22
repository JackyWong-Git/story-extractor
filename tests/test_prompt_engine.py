from app.services.prompt_engine import build_system_prompt
from app.services.state_machine import Stage


class TestBuildSystemPrompt:
    def test_all_stages_produce_non_empty_prompt(self):
        for stage in Stage:
            prompt = build_system_prompt(stage)
            assert len(prompt) > 0, f"Empty prompt for {stage}"

    def test_all_stages_include_red_lines(self):
        for stage in Stage:
            prompt = build_system_prompt(stage)
            assert "最高对话红线" in prompt, f"Missing red lines in {stage}"

    def test_all_stages_include_role_definition(self):
        for stage in Stage:
            prompt = build_system_prompt(stage)
            assert "故事萃取师" in prompt, f"Missing role definition in {stage}"

    def test_all_stages_include_three_line_model(self):
        for stage in Stage:
            prompt = build_system_prompt(stage)
            assert "事件线" in prompt, f"Missing three-line model in {stage}"

    def test_late_stages_include_word_count(self):
        for stage in (Stage.OUTLINE, Stage.POLISH, Stage.DONE):
            prompt = build_system_prompt(stage)
            assert "1500-2000字" in prompt, f"Missing word count in {stage}"

    def test_early_stages_exclude_word_count(self):
        for stage in (Stage.ONBOARDING, Stage.MATERIAL, Stage.EVENT_LINE, Stage.EMOTION_LINE, Stage.THOUGHT_LINE):
            prompt = build_system_prompt(stage)
            assert "1500-2000字" not in prompt, f"Unexpected word count in {stage}"

    def test_includes_user_info_when_provided(self):
        user_info = {"name": "小明", "department": "技术部", "position": "工程师"}
        prompt = build_system_prompt(Stage.ONBOARDING, user_info)
        assert "小明" in prompt
        assert "技术部" in prompt
        assert "工程师" in prompt

    def test_user_info_not_in_prompt_when_not_provided(self):
        prompt = build_system_prompt(Stage.ONBOARDING)
        assert "当前员工信息" not in prompt

    def test_onboarding_prompt_contains_greeting(self):
        prompt = build_system_prompt(Stage.ONBOARDING)
        assert "故事萃取助手" in prompt

    def test_material_prompt_contains_story_type_guidance(self):
        prompt = build_system_prompt(Stage.MATERIAL)
        assert "故事形态" in prompt or "素材确认" in prompt

    def test_done_prompt_contains_output_requirements(self):
        prompt = build_system_prompt(Stage.DONE)
        assert "演绎锦囊" in prompt

    def test_all_stages_include_stage_tag_instruction(self):
        for stage in Stage:
            prompt = build_system_prompt(stage)
            assert "[STAGE:" in prompt, f"Missing stage tag instruction in {stage}"

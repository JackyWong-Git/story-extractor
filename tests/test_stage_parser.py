from app.utils.stage_parser import extract_stage, strip_tags


class TestExtractStage:
    def test_extracts_new_format(self):
        assert extract_stage("hello [STAGE:MATERIAL]") == "MATERIAL"

    def test_extracts_legacy_format(self):
        assert extract_stage("hello <!--STAGE:MATERIAL-->") == "MATERIAL"

    def test_extracts_done_stage(self):
        assert extract_stage("[STAGE:DONE] done") == "DONE"

    def test_returns_none_for_no_tag(self):
        assert extract_stage("no tag here") is None

    def test_returns_none_for_empty_string(self):
        assert extract_stage("") is None

    def test_extracts_first_stage_only(self):
        result = extract_stage("[STAGE:EVENT_LINE] then [STAGE:DONE]")
        assert result == "EVENT_LINE"

    def test_handles_multiline(self):
        text = "Great story!\n\nLet me help you.\n[STAGE:OUTLINE]"
        assert extract_stage(text) == "OUTLINE"


class TestStripTags:
    def test_strips_new_format(self):
        assert strip_tags("hello [STAGE:MATERIAL] world") == "hello world"

    def test_strips_legacy_format(self):
        assert strip_tags("text <!--STAGE:DONE-->") == "text"

    def test_collapses_double_spaces(self):
        assert strip_tags("hello  world") == "hello world"

    def test_preserves_normal_text(self):
        assert strip_tags("hello world") == "hello world"

    def test_handles_empty_string(self):
        assert strip_tags("") == ""

    def test_handles_only_tags(self):
        assert strip_tags("[STAGE:ONBOARDING]") == ""

    def test_strips_both_formats(self):
        result = strip_tags("hello [STAGE:MATERIAL] world <!--STAGE:DONE-->")
        assert result == "hello world"

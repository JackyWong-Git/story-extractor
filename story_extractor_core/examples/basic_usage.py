#!/usr/bin/env python3
"""Minimal example: run the story extractor with MockBackend."""

import asyncio
from story_extractor_core import (
    StoryExtractor,
    MockBackend,
    UserInfo,
    infer_stage_from_history,
)


async def main():
    backend = MockBackend(
        responses=[
            "你好！我是故事萃取助手，怎么称呼你？ [STAGE:ONBOARDING]",
            "了解了。最近工作中有没有让你特别有感触的事？ [STAGE:MATERIAL]",
            "能详细说说那个项目吗？ [STAGE:MATERIAL]",
            "当时发生了什么关键事件？ [STAGE:EVENT_LINE]",
            "当时你是什么感受？ [STAGE:EMOTION_LINE]",
            "你从中领悟到了什么？ [STAGE:THOUGHT_LINE]",
        ]
    )
    extractor = StoryExtractor(llm=backend)

    history: list[dict[str, str]] = []
    current_stage = "ONBOARDING"

    user_info = UserInfo(name="小李", department="研发部", position="高级工程师")

    print("=== Story Extractor Demo ===\n")

    user_inputs = [
        "你好",
        "我叫小李，在研发部做高级工程师",
        "最近做了一个跨部门协作的项目",
        "当时两个团队对技术方案分歧很大",
        "压力很大，但也觉得是个机会",
        "明白了沟通比技术本身更重要",
    ]

    for msg in user_inputs:
        history.append({"role": "user", "content": msg})
        result = await extractor.continue_conversation(
            history=history,
            current_stage=current_stage,
            user_info=user_info,
        )
        history.append({"role": "assistant", "content": result.raw_response})
        print(f"  Stage: {current_stage} -> {result.new_stage}")
        print(f"  AI: {result.clean_text[:100]}...")
        print()
        current_stage = result.new_stage

    # Show that stage can be recovered from history
    recovered = infer_stage_from_history(history)
    print(f"Stage recovered from history: {recovered}")
    print(f"Backend called {len(backend.calls)} times")


if __name__ == "__main__":
    asyncio.run(main())

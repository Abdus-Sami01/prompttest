import pytest
from prompttest.types import Assertion, AssertionType, PromptTestCase
from prompttest.multi_model import ModelConfig, run_multi_model


def echo_llm(prompt: str) -> str:
    return prompt


def upper_llm(prompt: str) -> str:
    return prompt.upper()


class TestMultiModel:
    def test_two_models(self):
        tests = [
            PromptTestCase(name="t1", prompt="hello", assertions=[
                Assertion(type=AssertionType.CONTAINS, value="hello"),
            ]),
        ]
        models = [
            ModelConfig(name="echo", llm_fn=echo_llm),
            ModelConfig(name="upper", llm_fn=upper_llm),
        ]
        result = run_multi_model(models, "multi", tests)
        assert "echo" in result.model_names
        assert "upper" in result.model_names
        assert result.results["echo"].passed == 1
        assert result.results["upper"].passed == 1

    def test_best_and_worst(self):
        tests = [
            PromptTestCase(name="exact", prompt="hello", assertions=[
                Assertion(type=AssertionType.EXACT, value="hello"),
            ]),
        ]
        models = [
            ModelConfig(name="echo", llm_fn=echo_llm),
            ModelConfig(name="upper", llm_fn=upper_llm),
        ]
        result = run_multi_model(models, "compare", tests)
        assert result.best_model() == "echo"
        assert result.worst_model() == "upper"

    def test_summary_table(self):
        tests = [
            PromptTestCase(name="t1", prompt="hello", assertions=[
                Assertion(type=AssertionType.CONTAINS, value="hello"),
            ]),
        ]
        models = [
            ModelConfig(name="echo", llm_fn=echo_llm),
        ]
        result = run_multi_model(models, "table", tests)
        table = result.summary_table()
        assert len(table) == 1
        assert table[0]["model"] == "echo"
        assert table[0]["pass_rate"] == 1.0

    def test_tag_filtering(self):
        tests = [
            PromptTestCase(name="fast", prompt="hello", assertions=[
                Assertion(type=AssertionType.CONTAINS, value="hello"),
            ], tags=["smoke"]),
            PromptTestCase(name="slow", prompt="world", assertions=[
                Assertion(type=AssertionType.CONTAINS, value="missing"),
            ], tags=["full"]),
        ]
        models = [ModelConfig(name="echo", llm_fn=echo_llm)]
        result = run_multi_model(models, "tagged", tests, tags=["smoke"])
        assert result.results["echo"].total == 1

import pytest
from prompttest.types import Assertion, AssertionType
from prompttest.assertions import check_assertion, register_assertion, _custom_checkers


@pytest.fixture(autouse=True)
def clear_custom_checkers():
    _custom_checkers.clear()
    yield
    _custom_checkers.clear()


class TestCustomAssertion:
    def test_register_and_use(self):
        def word_count(response, config):
            min_words = config.get("min_words", 1) if isinstance(config, dict) else 1
            count = len(response.split())
            return count >= min_words

        register_assertion("word_count", word_count)
        a = Assertion(
            type=AssertionType.CUSTOM,
            value={"function": "word_count", "min_words": 3},
        )
        r = check_assertion(a, "hello beautiful world")
        assert r.passed is True

    def test_unregistered_fails(self):
        a = Assertion(type=AssertionType.CUSTOM, value={"function": "missing_fn"})
        r = check_assertion(a, "hello")
        assert r.passed is False
        assert "not registered" in r.message

    def test_string_shorthand(self):
        register_assertion("always_pass", lambda resp, cfg: True)
        a = Assertion(type=AssertionType.CUSTOM, value="always_pass")
        r = check_assertion(a, "anything")
        assert r.passed is True

    def test_tuple_return(self):
        def detailed(response, config):
            return (True, len(response))

        register_assertion("detailed", detailed)
        a = Assertion(type=AssertionType.CUSTOM, value="detailed")
        r = check_assertion(a, "hello")
        assert r.passed is True
        assert r.actual == 5

    def test_exception_caught(self):
        def broken(response, config):
            raise ValueError("intentional")

        register_assertion("broken", broken)
        a = Assertion(type=AssertionType.CUSTOM, value="broken")
        r = check_assertion(a, "hello")
        assert r.passed is False
        assert "intentional" in r.message

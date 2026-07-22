import json
import pytest
from prompttest.types import Assertion, AssertionType
from prompttest.assertions import check_assertion


class TestExact:
    def test_exact_match(self):
        a = Assertion(type=AssertionType.EXACT, value="hello world")
        r = check_assertion(a, "hello world")
        assert r.passed is True

    def test_exact_strips_whitespace(self):
        a = Assertion(type=AssertionType.EXACT, value="hello")
        r = check_assertion(a, "  hello  ")
        assert r.passed is True

    def test_exact_mismatch(self):
        a = Assertion(type=AssertionType.EXACT, value="hello")
        r = check_assertion(a, "goodbye")
        assert r.passed is False


class TestContains:
    def test_contains_present(self):
        a = Assertion(type=AssertionType.CONTAINS, value="python")
        r = check_assertion(a, "I love Python programming")
        assert r.passed is True

    def test_contains_case_insensitive(self):
        a = Assertion(type=AssertionType.CONTAINS, value="PYTHON")
        r = check_assertion(a, "python is great")
        assert r.passed is True

    def test_contains_missing(self):
        a = Assertion(type=AssertionType.CONTAINS, value="rust")
        r = check_assertion(a, "python is great")
        assert r.passed is False


class TestNotContains:
    def test_not_contains_absent(self):
        a = Assertion(type=AssertionType.NOT_CONTAINS, value="error")
        r = check_assertion(a, "everything is fine")
        assert r.passed is True

    def test_not_contains_present(self):
        a = Assertion(type=AssertionType.NOT_CONTAINS, value="error")
        r = check_assertion(a, "there was an Error")
        assert r.passed is False


class TestRegex:
    def test_regex_match(self):
        a = Assertion(type=AssertionType.REGEX, value=r"\d{3}-\d{4}")
        r = check_assertion(a, "Call 555-1234")
        assert r.passed is True
        assert r.actual == "555-1234"

    def test_regex_no_match(self):
        a = Assertion(type=AssertionType.REGEX, value=r"\d{3}-\d{4}")
        r = check_assertion(a, "no numbers here")
        assert r.passed is False

    def test_regex_invalid_pattern(self):
        a = Assertion(type=AssertionType.REGEX, value=r"[invalid")
        r = check_assertion(a, "test")
        assert r.passed is False
        assert "invalid regex" in r.message


class TestStartsEndsWith:
    def test_starts_with(self):
        a = Assertion(type=AssertionType.STARTS_WITH, value="Hello")
        r = check_assertion(a, "Hello, world!")
        assert r.passed is True

    def test_starts_with_fail(self):
        a = Assertion(type=AssertionType.STARTS_WITH, value="Hello")
        r = check_assertion(a, "Goodbye, world!")
        assert r.passed is False

    def test_ends_with(self):
        a = Assertion(type=AssertionType.ENDS_WITH, value="world!")
        r = check_assertion(a, "Hello, world!")
        assert r.passed is True

    def test_ends_with_fail(self):
        a = Assertion(type=AssertionType.ENDS_WITH, value="world!")
        r = check_assertion(a, "Hello, universe!")
        assert r.passed is False


class TestLength:
    def test_length_min_pass(self):
        a = Assertion(type=AssertionType.LENGTH_MIN, value=5)
        r = check_assertion(a, "hello world")
        assert r.passed is True

    def test_length_min_fail(self):
        a = Assertion(type=AssertionType.LENGTH_MIN, value=100)
        r = check_assertion(a, "short")
        assert r.passed is False

    def test_length_max_pass(self):
        a = Assertion(type=AssertionType.LENGTH_MAX, value=20)
        r = check_assertion(a, "hello")
        assert r.passed is True

    def test_length_max_fail(self):
        a = Assertion(type=AssertionType.LENGTH_MAX, value=3)
        r = check_assertion(a, "hello world")
        assert r.passed is False


class TestSchema:
    def test_schema_valid_json(self):
        schema = {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}
        a = Assertion(type=AssertionType.SCHEMA, value=schema)
        r = check_assertion(a, json.dumps({"name": "Alice"}))
        assert r.passed is True

    def test_schema_invalid_json(self):
        schema = {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}
        a = Assertion(type=AssertionType.SCHEMA, value=schema)
        r = check_assertion(a, "not json")
        assert r.passed is False
        assert "not valid JSON" in r.message

    def test_schema_validation_error(self):
        schema = {"type": "object", "properties": {"age": {"type": "integer"}}, "required": ["age"]}
        a = Assertion(type=AssertionType.SCHEMA, value=schema)
        r = check_assertion(a, json.dumps({"age": "not a number"}))
        assert r.passed is False

    def test_schema_from_string(self):
        schema_str = json.dumps({"type": "object", "properties": {"x": {"type": "integer"}}})
        a = Assertion(type=AssertionType.SCHEMA, value=schema_str)
        r = check_assertion(a, json.dumps({"x": 42}))
        assert r.passed is True


class TestUnknownType:
    def test_unknown_assertion_type(self):
        a = Assertion(type=AssertionType.COST_MAX, value=0.01)
        r = check_assertion(a, "response")
        assert r.passed is False
        assert "unknown" in r.message

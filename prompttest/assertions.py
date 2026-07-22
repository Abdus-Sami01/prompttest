from __future__ import annotations

import re
from typing import Any

from prompttest.types import Assertion, AssertionResult, AssertionType


_custom_checkers: dict[str, Any] = {}


def register_assertion(name: str, checker_fn) -> None:
    _custom_checkers[name] = checker_fn


def check_assertion(assertion: Assertion, response: str) -> AssertionResult:
    if assertion.type == AssertionType.CUSTOM:
        return _check_custom(assertion, response)

    checkers = {
        AssertionType.EXACT: _check_exact,
        AssertionType.CONTAINS: _check_contains,
        AssertionType.NOT_CONTAINS: _check_not_contains,
        AssertionType.REGEX: _check_regex,
        AssertionType.STARTS_WITH: _check_starts_with,
        AssertionType.ENDS_WITH: _check_ends_with,
        AssertionType.LENGTH_MIN: _check_length_min,
        AssertionType.LENGTH_MAX: _check_length_max,
        AssertionType.SEMANTIC: _check_semantic,
        AssertionType.SCHEMA: _check_schema,
        AssertionType.SENTIMENT: _check_sentiment,
    }

    checker = checkers.get(assertion.type)
    if checker is None:
        return AssertionResult(
            assertion=assertion,
            passed=False,
            actual=None,
            message=f"unknown assertion type: {assertion.type.value}",
        )

    return checker(assertion, response)


def _check_exact(assertion: Assertion, response: str) -> AssertionResult:
    expected = str(assertion.value)
    passed = response.strip() == expected.strip()
    return AssertionResult(
        assertion=assertion,
        passed=passed,
        actual=response.strip(),
        message="" if passed else f"expected exact: {expected!r}",
    )


def _check_contains(assertion: Assertion, response: str) -> AssertionResult:
    target = str(assertion.value).lower()
    passed = target in response.lower()
    return AssertionResult(
        assertion=assertion,
        passed=passed,
        actual=response,
        message="" if passed else f"response missing: {assertion.value!r}",
    )


def _check_not_contains(assertion: Assertion, response: str) -> AssertionResult:
    target = str(assertion.value).lower()
    passed = target not in response.lower()
    return AssertionResult(
        assertion=assertion,
        passed=passed,
        actual=response,
        message="" if passed else f"response contains forbidden: {assertion.value!r}",
    )


def _check_regex(assertion: Assertion, response: str) -> AssertionResult:
    pattern = str(assertion.value)
    try:
        match = re.search(pattern, response)
        passed = match is not None
    except re.error as e:
        return AssertionResult(
            assertion=assertion,
            passed=False,
            actual=None,
            message=f"invalid regex: {e}",
        )
    return AssertionResult(
        assertion=assertion,
        passed=passed,
        actual=match.group(0) if match else None,
        message="" if passed else f"no match for pattern: {pattern}",
    )


def _check_starts_with(assertion: Assertion, response: str) -> AssertionResult:
    prefix = str(assertion.value)
    passed = response.strip().startswith(prefix)
    return AssertionResult(
        assertion=assertion,
        passed=passed,
        actual=response[:len(prefix) + 20],
        message="" if passed else f"expected prefix: {prefix!r}",
    )


def _check_ends_with(assertion: Assertion, response: str) -> AssertionResult:
    suffix = str(assertion.value)
    passed = response.strip().endswith(suffix)
    return AssertionResult(
        assertion=assertion,
        passed=passed,
        actual=response[-len(suffix) - 20:],
        message="" if passed else f"expected suffix: {suffix!r}",
    )


def _check_length_min(assertion: Assertion, response: str) -> AssertionResult:
    min_len = int(assertion.value)
    actual_len = len(response)
    passed = actual_len >= min_len
    return AssertionResult(
        assertion=assertion,
        passed=passed,
        actual=actual_len,
        message="" if passed else f"length {actual_len} < minimum {min_len}",
    )


def _check_length_max(assertion: Assertion, response: str) -> AssertionResult:
    max_len = int(assertion.value)
    actual_len = len(response)
    passed = actual_len <= max_len
    return AssertionResult(
        assertion=assertion,
        passed=passed,
        actual=actual_len,
        message="" if passed else f"length {actual_len} > maximum {max_len}",
    )


def _check_semantic(assertion: Assertion, response: str) -> AssertionResult:
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError:
        return AssertionResult(
            assertion=assertion,
            passed=False,
            actual=None,
            message="sentence-transformers not installed (pip install prompttest[semantic])",
        )

    expected = str(assertion.value)
    threshold = assertion.threshold

    model = _get_semantic_model()
    embeddings = model.encode([expected, response])
    similarity = float(_cosine_similarity(embeddings[0], embeddings[1]))

    passed = similarity >= threshold
    return AssertionResult(
        assertion=assertion,
        passed=passed,
        actual=round(similarity, 4),
        message="" if passed else f"similarity {similarity:.4f} < threshold {threshold}",
    )


def _check_schema(assertion: Assertion, response: str) -> AssertionResult:
    try:
        import jsonschema
    except ImportError:
        return AssertionResult(
            assertion=assertion,
            passed=False,
            actual=None,
            message="jsonschema not installed (pip install prompttest[schema])",
        )

    import json

    schema = assertion.value
    if isinstance(schema, str):
        try:
            schema = json.loads(schema)
        except json.JSONDecodeError as e:
            return AssertionResult(
                assertion=assertion, passed=False, actual=None,
                message=f"invalid schema JSON: {e}",
            )

    try:
        data = json.loads(response)
    except json.JSONDecodeError as e:
        return AssertionResult(
            assertion=assertion, passed=False, actual=None,
            message=f"response not valid JSON: {e}",
        )

    validator = jsonschema.Draft202012Validator(schema)
    errors = list(validator.iter_errors(data))

    if not errors:
        return AssertionResult(assertion=assertion, passed=True, actual=data)

    messages = [f"{'.'.join(str(p) for p in e.absolute_path)}: {e.message}" for e in errors[:5]]
    return AssertionResult(
        assertion=assertion,
        passed=False,
        actual=data,
        message="; ".join(messages),
    )


def _check_sentiment(assertion: Assertion, response: str) -> AssertionResult:
    try:
        from transformers import pipeline as hf_pipeline
    except ImportError:
        return AssertionResult(
            assertion=assertion,
            passed=False,
            actual=None,
            message="transformers not installed (pip install prompttest[sentiment])",
        )

    config = assertion.value
    if isinstance(config, str):
        expected_label = config.lower()
        min_score = assertion.threshold
    elif isinstance(config, dict):
        expected_label = config.get("label", "positive").lower()
        min_score = config.get("min_score", assertion.threshold)
    else:
        return AssertionResult(
            assertion=assertion, passed=False, actual=None,
            message="sentiment value must be label string or {label, min_score} dict",
        )

    classifier = _get_sentiment_model()
    result = classifier(response[:512])[0]
    actual_label = result["label"].lower()
    actual_score = result["score"]

    passed = actual_label == expected_label and actual_score >= min_score
    return AssertionResult(
        assertion=assertion,
        passed=passed,
        actual={"label": actual_label, "score": round(actual_score, 4)},
        message="" if passed else f"got {actual_label} ({actual_score:.4f}), want {expected_label} (>={min_score})",
    )


_semantic_model_cache: Any = None


def _get_semantic_model():
    global _semantic_model_cache
    if _semantic_model_cache is None:
        from sentence_transformers import SentenceTransformer
        _semantic_model_cache = SentenceTransformer("all-MiniLM-L6-v2")
    return _semantic_model_cache


_sentiment_model_cache: Any = None


def _get_sentiment_model():
    global _sentiment_model_cache
    if _sentiment_model_cache is None:
        from transformers import pipeline as hf_pipeline
        _sentiment_model_cache = hf_pipeline("sentiment-analysis")
    return _sentiment_model_cache


def _check_custom(assertion: Assertion, response: str) -> AssertionResult:
    value = assertion.value
    if isinstance(value, dict):
        fn_name = value.get("function", value.get("name"))
    elif isinstance(value, str):
        fn_name = value
    else:
        fn_name = None

    if fn_name is None or fn_name not in _custom_checkers:
        return AssertionResult(
            assertion=assertion,
            passed=False,
            actual=None,
            message=f"custom assertion not registered: {fn_name!r}",
        )

    checker_fn = _custom_checkers[fn_name]
    try:
        result = checker_fn(response, assertion.value)
        if isinstance(result, bool):
            return AssertionResult(assertion=assertion, passed=result, actual=response)
        if isinstance(result, tuple) and len(result) == 2:
            return AssertionResult(assertion=assertion, passed=result[0], actual=result[1])
        if isinstance(result, AssertionResult):
            return result
        return AssertionResult(assertion=assertion, passed=bool(result), actual=response)
    except Exception as e:
        return AssertionResult(
            assertion=assertion,
            passed=False,
            actual=None,
            message=f"custom assertion error: {e}",
        )


def _cosine_similarity(a, b) -> float:
    import numpy as np
    a = np.array(a)
    b = np.array(b)
    dot = np.dot(a, b)
    norm = np.linalg.norm(a) * np.linalg.norm(b)
    if norm == 0:
        return 0.0
    return dot / norm

import json
from decimal import Decimal

import pytest
from llm_cost_core.usage import count, label, load, parse, prices, summary


def event(**kwargs):
    return dict(model="gpt-4o", input_tokens=100, output_tokens=50, **kwargs)


@pytest.mark.parametrize("value", [0, 1, 90, 10**12])
def test_counts(value):
    assert count(value) == value


@pytest.mark.parametrize(
    "value", [-1, 10**12 + 1, 1.5, "8", True, None, [], {}, float("nan")]
)
def test_bad_counts(value):
    with pytest.raises(ValueError):
        count(value)


@pytest.mark.parametrize("value", ["", " ", None, 2, True, "\n", "foo\x00bar"])
def test_bad_labels(value):
    with pytest.raises(ValueError):
        label(value)


@pytest.mark.parametrize(
    "status,failed",
    [
        (200, False),
        (201, False),
        (429, True),
        (500, True),
        ("ok", False),
        ("error", True),
        ("timeout", True),
        ("completed", False),
        ("rate_limited", True),
        ("FAILED", True),
    ],
)
def test_status(status, failed):
    assert parse(event(status=status)).failed == failed


@pytest.mark.parametrize("status", [0, 600, None, False, "pending", {}, "２００"])
def test_bad_status(status):
    with pytest.raises(ValueError):
        parse(event(status=status))


@pytest.mark.parametrize("stamp", ["2026-01-01T00:00:00Z", "2026-01-01T02:00:00+02:00"])
def test_timestamp(stamp):
    assert parse(event(timestamp=stamp)).time == 1767225600


@pytest.mark.parametrize("stamp", ["2026-01-01", "2026-01-01T00:00:00", "not-time", 23])
def test_bad_stamp(stamp):
    with pytest.raises(ValueError):
        parse(event(timestamp=stamp))


@pytest.mark.parametrize(
    "payload",
    [
        dict(input_tokens=100, output_tokens=50, cached_input_tokens=30),
        dict(
            usage=dict(
                prompt_tokens=100,
                completion_tokens=50,
                prompt_tokens_details=dict(cached_tokens=30),
            )
        ),
        dict(
            usage=dict(
                input_tokens=100,
                output_tokens=50,
                input_tokens_details=dict(cached_tokens=30),
            )
        ),
        dict(usage=dict(input_tokens=70, output_tokens=50, cache_read_input_tokens=30)),
        dict(
            usage=dict(
                input_tokens=60,
                output_tokens=50,
                cache_read_input_tokens=30,
                cache_creation_input_tokens=10,
            )
        ),
        dict(
            usageMetadata=dict(
                promptTokenCount=100,
                candidatesTokenCount=40,
                thoughtsTokenCount=10,
                cachedContentTokenCount=30,
            )
        ),
    ],
)
def test_schema_equivalence(payload):
    c = parse(dict(model="gpt-4o", **payload))
    assert (c.inputs, c.cached, c.outputs) == (100, 30, 50)
    assert c.cost(prices()) == Decimal("0.0007125")


@pytest.mark.parametrize(
    "payload",
    [
        None,
        [],
        {},
        dict(model="gpt-4o", usage=[]),
        event(cached_input_tokens=101),
        dict(
            model="gpt-4o",
            usage=dict(
                input_tokens=2,
                output_tokens=1,
                cache_read_input_tokens=1,
                cached_input_tokens=1,
            ),
        ),
        dict(
            model="gpt-4o",
            usage=dict(prompt_tokens=3, completion_tokens=2, prompt_tokens_details=[1]),
        ),
    ],
)
def test_reject_bad_rows(payload):
    with pytest.raises((ValueError, KeyError)):
        parse(payload)


def test_gemini_model_version():
    c = parse(
        dict(
            modelVersion="gpt-4o",
            usageMetadata=dict(promptTokenCount=100, candidatesTokenCount=50),
        )
    )
    assert c.model == "gpt-4o"


def test_missing_fields_are_not_zero():
    with pytest.raises(KeyError):
        parse(dict(model="gpt-4o", input_tokens=2))


def test_rates_default():
    assert prices()["gpt-4o"] == (Decimal("2.5"), Decimal("1.25"), Decimal(10))


@pytest.mark.parametrize(
    "payload",
    [
        {},
        [],
        {"x": {}},
        {"x": dict(input=1, cached_input=0)},
        {"x": dict(input=-1, cached_input=0, output=1)},
        {"x": dict(input="1", cached_input=0, output=1)},
        {"x": dict(input=True, cached_input=0, output=1)},
        {"x": dict(input=float("nan"), cached_input=0, output=1)},
        {"x": dict(input=10**7, cached_input=0, output=1)},
    ],
)
def test_bad_prices(tmp_path, payload):
    p = tmp_path / "pricing.json"
    p.write_text(json.dumps(payload))
    with pytest.raises(ValueError):
        prices(p)


def test_custom_prices_and_local_priority(tmp_path, monkeypatch):
    p = tmp_path / "pricing.json"
    p.write_text('{"gpt-4o":{"input":0.1,"cached_input":0,"output":0.2}}')
    monkeypatch.chdir(tmp_path)
    assert parse(event()).cost(prices()) == Decimal("0.00002")


def test_load_context(tmp_path):
    p = tmp_path / "bad.jsonl"
    p.write_text("\n{}\n")
    with pytest.raises(ValueError, match="bad.jsonl:2"):
        load(p, prices())


@pytest.mark.parametrize(
    "text",
    ["", "\n  \n", "{", "[]", '{"model":"unknown","input_tokens":0,"output_tokens":0}'],
)
def test_load_rejections(tmp_path, text):
    p = tmp_path / "bad.jsonl"
    p.write_text(text)
    with pytest.raises(ValueError):
        load(p, prices())


def test_summary(tmp_path):
    p = tmp_path / "a.jsonl"
    p.write_text(
        "\n" + json.dumps(event()) + "\n\n" + json.dumps(event(status=500)) + "\n"
    )
    d = summary(load(p, prices()), prices())
    assert d == dict(
        requests=2,
        input_tokens=200,
        cached_input_tokens=0,
        output_tokens=100,
        failures=1,
        estimated_usd=0.0015,
    )

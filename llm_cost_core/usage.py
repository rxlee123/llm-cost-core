"""Offline usage normalization and USD estimation."""

import json
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from pathlib import Path

DEFAULT = Path(__file__).with_name("pricing.json")


def label(value):
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise ValueError("expected a nonempty printable label")
    return value


def count(value):
    if type(value) is not int or not 0 <= value <= 10**12:
        raise ValueError("expected integer count in [0, 10^12]")
    return value


def prices(path=None):
    source = Path(path) if path else Path("pricing.json")
    if not path and not source.exists():
        source = DEFAULT
    data = json.loads(source.read_text(encoding="utf8"), parse_float=Decimal)
    if not isinstance(data, dict) or not data:
        raise ValueError("expected a nonempty model table")
    result = {}
    for name, row in data.items():
        if not isinstance(row, dict) or set(row) != {"input", "cached_input", "output"}:
            raise ValueError("each model needs input, cached_input and output rates")
        rates = [row[k] for k in ("input", "cached_input", "output")]
        if any(type(v) not in (int, Decimal) or not 0 <= v <= 10**6 for v in rates):
            raise ValueError("expected numeric USD rates in [0, 10^6]")
        result[label(name)] = tuple(map(Decimal, rates))
    return result


@dataclass(frozen=True)
class Call:
    model: str
    inputs: int
    cached: int
    outputs: int
    feature: str
    session: str | None
    time: float | None
    failed: bool
    latency: int | None

    def cost(self, table):
        if self.model not in table:
            raise ValueError(f"add model {self.model!r} to pricing.json")
        normal, read, output = table[self.model]
        return (
            (self.inputs - self.cached) * normal
            + self.cached * read
            + self.outputs * output
        ) / 10**6


def parse(row):
    if not isinstance(row, dict):
        raise ValueError("expected object")
    u = row.get("usageMetadata", row.get("usage", row))
    if not isinstance(u, dict):
        raise ValueError("invalid usage")
    if "promptTokenCount" in u:
        inputs = count(u["promptTokenCount"])
        cached = count(u.get("cachedContentTokenCount", 0))
        outputs = count(u["candidatesTokenCount"]) + count(
            u.get("thoughtsTokenCount", 0)
        )
    elif "prompt_tokens" in u or "input_tokens_details" in u:
        prefix, out = (
            ("prompt", "completion") if "prompt_tokens" in u else ("input", "output")
        )
        inputs, outputs = count(u[prefix + "_tokens"]), count(u[out + "_tokens"])
        details = u.get(prefix + "_tokens_details") or {}
        if not isinstance(details, dict):
            raise ValueError("invalid token details")
        cached = count(details.get("cached_tokens", u.get("cached_input_tokens", 0)))
    else:
        inputs, outputs = count(u["input_tokens"]), count(u["output_tokens"])
        cached = count(u.get("cached_input_tokens", 0))
        if "cache_read_input_tokens" in u or "cache_creation_input_tokens" in u:
            if "cached_input_tokens" in u:
                raise ValueError("ambiguous cache fields")
            cached = count(u.get("cache_read_input_tokens", 0))
            inputs += cached + count(u.get("cache_creation_input_tokens", 0))
    if cached > inputs:
        raise ValueError("cached input exceeds total input")
    stamp = row.get("timestamp")
    if stamp is not None:
        dt = datetime.fromisoformat(
            label(stamp).removesuffix("Z") + ("+00:00" if stamp.endswith("Z") else "")
        )
        if dt.tzinfo is None:
            raise ValueError("timestamp needs timezone")
        stamp = dt.timestamp()
    status = str(row.get("status", 200)).lower()
    if status.isascii() and status.isdigit() and 100 <= int(status) <= 599:
        failed = int(status) >= 400
    elif status in (
        "ok",
        "success",
        "completed",
        "error",
        "failed",
        "failure",
        "timeout",
        "rate_limited",
    ):
        failed = status not in ("ok", "success", "completed")
    else:
        raise ValueError("invalid status")
    return Call(
        label(row.get("model", row.get("modelVersion"))),
        inputs,
        cached,
        outputs,
        label(row.get("feature", "unassigned")),
        label(row["session_id"]) if "session_id" in row else None,
        stamp,
        failed,
        count(row["latency_ms"]) if "latency_ms" in row else None,
    )


def load(path, table):
    calls = []
    with Path(path).open(encoding="utf8") as stream:
        for n, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                call = parse(json.loads(line))
                call.cost(table)
                calls.append(call)
            except (ValueError, KeyError, OverflowError) as exc:
                raise ValueError(f"{path}:{n}: {exc}") from exc
    if not calls:
        raise ValueError("no usage events")
    return calls


def summary(calls, table):
    return dict(
        requests=len(calls),
        input_tokens=sum(c.inputs for c in calls),
        cached_input_tokens=sum(c.cached for c in calls),
        output_tokens=sum(c.outputs for c in calls),
        failures=sum(c.failed for c in calls),
        estimated_usd=float(sum(c.cost(table) for c in calls)),
    )

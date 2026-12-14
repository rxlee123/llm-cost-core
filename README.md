# llm-cost-core

[![CI](https://github.com/rxlee123/llm-cost-core/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/rxlee123/llm-cost-core/actions/workflows/ci.yml)

Estimate token spend from a JSONL log with Python 3.10+ and zero runtime dependencies. The CLI works offline. No account or API key required.

> **GitHub Action (CI)** · `uses: rxlee123/llm-cost-gate-action@v1`<br>
> [Copy the workflow for call traces](https://github.com/rxlee123/llm-cost-gate-action) · [LLM Cost Pro Kit · $19](https://rxlee3.gumroad.com/l/qnrdk)

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
llm-cost-core fixtures/starter.jsonl
cp llm_cost_core/pricing.json pricing.json
# Edit the reference rates before using real data.
llm-cost-core usage.jsonl --pricing pricing.json
```

The 20-event starter log is synthetic. Each UTF-8 line represents one call. A minimal generic row looks like this.

```json
{"model":"gpt-4o","input_tokens":100,"cached_input_tokens":30,"output_tokens":50}
```

Also accepts recorded `usage` objects with OpenAI prompt/completion counts, Responses input/output counts or Anthropic input/output and separate cache read/creation counts, plus Gemini `usageMetadata` with prompt and candidate counts. Include the model name at the top level. Normalize streaming exports to a single final usage record per attempt. Explicitly supply zero counts for unbilled failures. HTTP status codes ≥400 count as failures. Missing status defaults to success.

JSON output includes requests, failures, input tokens, cached input tokens, output tokens and estimated USD. Generic input includes cached tokens. Rates are USD per million tokens. Cost equals `(uncached × input + cache hits × cached_input + generated × output) / 1,000,000`. The CLI checks `--pricing`, then local `pricing.json`, then bundled illustrations. Invalid rows and unknown models exit 2. Model names must match the table exactly.

These estimates exclude taxes, media, tools, context tiers and storage. Cache creation uses the ordinary input rate. Check your current contract before drawing billing conclusions. This batch tool holds the log in memory.

| Capability | Free Core | $19 Pro Kit |
|---|---|---|
| Four usage families, editable pricing, JSON totals | Yes | Yes |
| MIT source, offline runtime and tests | Yes | Yes |
| Feature/model breakdown and session alerts | — | Yes |
| Prompt p95 diff, CI budgets and simulation | — | Yes |
| HTML, JUnit, PR Markdown, Docker and Actions | — | Yes |
| Synthetic examples | 20 calls | Two 200-call logs and generated reports |

[Get the Pro Kit for $19 USD](https://rxlee3.gumroad.com/l/qnrdk) if your team needs CI checks and investigation tools. Both editions permit commercial use and redistribution under MIT. Core is fully standalone.

Run `python -m pip install pytest` and `python -m pytest -q` for development. Installation may download build tools. AI-assisted development. No provider affiliation or savings guarantee.

## Engineering Guide

[Catch a retry storm that passes a dollar budget](docs/guides/llm-cost-retry-storm-ci-gates.md)

## Try it without installing anything

Use [`llm-cost-mcp-server`](https://github.com/rxlee123/llm-cost-mcp-server) in your MCP client. [Official MCP Registry](https://registry.modelcontextprotocol.io/) ID: `io.github.rxlee123/llm-cost-mcp-server`.

Try the same checks in your browser with the free [LLM Token Cost & Retry-Storm Calculator](https://rxlee123.github.io/tools/llm-cost-calculator.html) page — no install, no upload, no account. It loads a local fixture you can edit and copies a ready-to-paste CI gate when you are done.

## Retry-storm audit

Use the free [Retry-Storm Simulator](https://rxlee123.github.io/tools/llm-retry-storm-simulator.html) or run the zero-dependency [llm_retry_audit.py audit CLI](https://gist.github.com/rxlee123/78c0ff33c2f18c1aa8094c0d263766ac) locally.

## Related tools

Other MIT cores:

- [agent-eval-core](https://github.com/rxlee123/agent-eval-core)
- [mcp-guard-core](https://github.com/rxlee123/mcp-guard-core)
- [mcp-server-starter-core](https://github.com/rxlee123/mcp-server-starter-core)
- [rag-eval-core](https://github.com/rxlee123/rag-eval-core)

[Compare all five kits](https://rxlee123.github.io/) or [buy the Complete 5-in-1 Suite Bundle for $39](https://rxlee3.gumroad.com/l/qklfjg).

The [7-in-1 All-Access Suite ($49)](https://rxlee3.gumroad.com/l/memccg) saves $80 compared with buying all seven kits separately.

[Free browser tool](https://rxlee123.github.io/tools/llm-cost-calculator.html) · [All free tools](https://rxlee123.github.io/tools/) · [Fixed-scope RannyX Engineering Studio services](https://rxlee123.github.io/#services)


Context packing: [llm_context_pack_audit.py](https://gist.github.com/rxlee123/4a3962216671001a1d60c12f3ebbd478) — stdlib prompt/RAG budget audit.

Use the [Agent Tool-Loop Budget Guard](https://rxlee123.github.io/tools/agent-tool-loop-budget-guard.html) to see how growing context affects cost and which call would exceed your budget.

Set spending limits for agent loops with [agent_loop_budget_guard.py](https://gist.github.com/rxlee123/fda7178725326624666e65be56c3cc01).

Tool #20: [LLM Context-Window Packer](https://rxlee123.github.io/tools/llm-context-window-packer.html) — fit prompts, RAG context, and tool output to a model budget.

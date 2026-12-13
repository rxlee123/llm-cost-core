# Catch a retry storm that passes a dollar budget

Two requests complete successfully. One took three attempts. A dashboard that records only final responses shows two healthy calls. A billing export can also look fine when the failed attempts are cheap. Keep one row per attempt so CI can check retry pressure independently of spend.

## Reproduce the discrepancy offline

Run this in a clean [LLM Cost Core](https://github.com/rxlee123/llm-cost-core) checkout with Python 3.10+ and a POSIX shell. The first failure has zero billed usage. The second has 100 billed input tokens. Use zero only when the provider confirms it.

```sh
cat > attempts.jsonl <<'JSON'
{"model":"gpt-4o","request_id":"a","attempt":1,"status":429,"input_tokens":0,"output_tokens":0}
{"model":"gpt-4o","request_id":"b","attempt":1,"status":200,"input_tokens":100,"output_tokens":20}
{"model":"gpt-4o","request_id":"a","attempt":2,"status":503,"input_tokens":100,"output_tokens":0}
{"model":"gpt-4o","request_id":"a","attempt":3,"status":200,"input_tokens":100,"output_tokens":20}
JSON
python3 -m llm_cost_core attempts.jsonl
```

Core counts four calls, two failures, 300 input tokens and 40 output tokens. At the illustrative rates of $2.50 and $10 per million input and output tokens, respectively, that comes to $0.00115. Check the rates against your contract before setting a budget.

## Check the denominator

The [MIT gate](https://github.com/rxlee123/llm-cost-gate-action) counts attempts 2 and 3 of `a` as retries even though `b` finished in between. That gives 2/4 = 50%. A terminal failure would contribute to the failure count without generating another retry. As a control, remove the last row. Now two calls still failed, but only 1/3 of calls are retries. A falling retry ratio alone can hide abandoned requests. Track completion separately.

Use opaque IDs unique to each logical request. Keep the same ID across attempts. Omit prompts and responses. For cached usage, include cache hits in total input and export the subset as `cached_input_tokens` for Core and `cached_tokens` for the Action. This fixture uses no cache.

## Require both budgets

After checkout and trace generation, add this step under `jobs.<job>.steps` on an Ubuntu runner. The fixture deliberately fails the retry limit while passing both other limits.

```yaml
- name: Check attempt budgets
  uses: rxlee123/llm-cost-gate-action@473dc4a8adf798e494ccb2ebc0f62221c911061a
  with:
    trace-file: attempts.jsonl
    max-total-cost-usd: '0.01'
    max-retry-ratio: '0.40'
    max-p95-tokens-per-call: '150'
```

At four calls the nearest-rank p95 is the largest input-plus-output count, 120. Set the retry limit to `0.50` for one passing control run. Equality passes. Replace the fixture with fresh traces from the same workload on every build before enforcing the step. Compare equal volumes and report sample size alongside the ratio. On small batches, a single extra attempt can flip the result.

**Disclosure.** We maintain this free MIT project and sell the [LLM Cost & Retry-Storm Profiler Pro Kit](https://rxlee3.gumroad.com/l/qnrdk) and the [$39 Complete 5-in-1 Suite Bundle](https://rxlee3.gumroad.com/l/qklfjg). The examples require no purchase. [Compare editions](https://rxlee123.github.io/). Written with AI assistance.

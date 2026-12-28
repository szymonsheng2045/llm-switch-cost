# How many regressions can three fewer passes hide?

**Between 3 and 30** on two archived Aider runs. Moving from high to medium reasoning effort saved $11.3899 in run costs over 225 tasks. Whether that covers the extra work depends on what you pay to fix a failure and what it costs to investigate a *new* failure.

[Explore the 10-to-11 regression break-even point](https://szymonsheng2045.github.io/llm-switch-cost/)

[Reproduce the fixed-cost example in your browser](https://a2a-crucible.xyz/llm-switch-cost/?utm_source=github&utm_medium=referral&utm_campaign=llm-switch-225&utm_content=readme) · [Inspect all 28 triage scenarios](sensitivity.csv) · [Check the upstream rows](https://github.com/Aider-AI/aider/blob/5dc9490bb35f9729ef2c95d00a19ccd30c26339c/aider/website/_data/polyglot_leaderboard.yml#L1715-L1775)

## Which tool fits my data?

| What you have | What you can check |
| --- | --- |
| Two pass counts for the same tasks | The aggregate CLI below gives a range of possible regressions. Totals cannot identify the failed tasks. |
| Two LLM eval CSVs with task IDs, costs and pass/fail labels | [A2A Crucible’s AI Model Cost Lab](https://a2a-crucible.xyz/?utm_source=github&utm_medium=referral&utm_campaign=llm-paired&utm_content=readme#compare) matches rows by ID in your browser and shows the cost after rework for free. |

**Try a separate, simulated example.** Download the [current CSV](https://a2a-crucible.xyz/example-current.csv) and [candidate CSV](https://a2a-crucible.xyz/example-candidate.csv). Drop both into the browser tool. The 24 invoices are in different orders. Check INV-308 and INV-319. Both went from pass to fail. At $5 per fix and no extra investigation, $23.04 in fee savings falls to $13.04. INV-319 is critical, so hold the switch.

## Compare two LLM eval CSVs by task ID

Run the offline check with Python 3.9+ from the [v1.1.0 source](https://github.com/szymonsheng2045/llm-switch-cost/tree/v1.1.0). No installation or network access is needed after download.

```sh
python3 paired.py examples/current.csv examples/candidate.csv --fix 5 --extra 0.50
```

Compare with [the expected Markdown report](examples/result.md). The two regressions add $1 of investigation on top of $10 in extra repairs. That leaves $12.04 saved, but the candidate still fails a critical task. **Cost per pass cannot price that review.** The tool takes your labor estimates as inputs. It cannot measure them or judge a model's answers.

- Export a UTF-8 CSV for each run with `task_id,cost,passed`. Use stable, case-sensitive IDs for the same tasks and grading rule. Row order can differ. Use 1 or 0 for pass and fail. Costs are unsigned USD decimals, up to 12 fractional digits. Include the cost of retries once.
- Optionally include `group` and `critical` (1 or 0). A critical label on either side counts. Blank flags, duplicate or unmatched IDs and inconsistent nonempty groups stop the check. Leave out customer text and secrets.
- Set `--fix` to the average repair cost for each failure in either run. Set `--extra` to extra investigation for each newly failing task. Do not count repair time twice. Recoveries reduce the repair bill, but cannot cancel a regression for triage.
- For a GitHub Actions job that already has these files, send the table to the job summary:

```sh
python3 paired.py current.csv candidate.csv --fix 5 --extra 0.50 --guard >> "$GITHUB_STEP_SUMMARY"
```

Invalid inputs exit 2. With `--guard`, critical candidate failures or nonpositive net savings exit 1. Otherwise the command exits 0. A zero exit can still include regressions. Review them before rollout. Output omits row IDs, groups and links. Check whether aggregate costs are safe to publish.

**Cite a run.** Record the [software version](CITATION.cff), task count, grading rule, two labor assumptions and result. Link to the version you used. Credit the upstream benchmark separately if applicable. The invoice fixture is synthetic and separate from the archived Aider study.

![Two possible pairings of the same 225 tasks show three or thirty newly failed cases](pairings.png)

## Would you ship the cheaper model?

Try [a blind review of 12 fictional support tickets](https://a2a-crucible.xyz/?utm_source=github&utm_medium=referral&utm_campaign=llm-review-12&utm_content=readme#trial). Choose **Try a real run**. On ticket 2, check who is supposed to send the receipt. Both answers kept the email address. Would you send either reply to a customer?

For your own test, paste one sanitized task and two answers. Local review is free and needs no sign-in or API key. The optional $19 allocation report uses your costs and pass/fail decisions. Cloud calls are separate and can use your provider credits.

If you maintain an LLM workflow, [open an issue](https://github.com/szymonsheng2045/llm-switch-cost/issues/new) with the failure category you’d block on and the decision you expected. Please leave out real prompts, outputs, keys and customer details.

## Run it locally

Python 3.9+ with the standard library. The calculations and tests work offline. No model requests, API keys or telemetry.

```sh
git clone https://github.com/szymonsheng2045/llm-switch-cost.git
cd llm-switch-cost
python3 switch_cost.py
python3 switch_cost.py --fix 2 --extra 0.50
python3 switch_cost.py --fix 2 --extra 0.50 --csv > my-scenarios.csv
python3 -m unittest
```

Use your own aggregate results with `--runs TASKS OLD_PASSES NEW_PASSES OLD_USD NEW_USD`. Count unique tasks, use the same tests and grading rules, and include retries and tool charges in the run totals. Avoid counting labor twice.

```sh
python3 switch_cost.py --runs 100 95 95 10 6 --fix 1
```

Both runs passed 95 tests. Anywhere from zero to five old successes could have broken. The $4 savings hold if each failure costs the same to fix and new failures carry no additional cost.

## What the published scores tell us

| GPT-5 reasoning effort | Date | Passed in up to two tries | Reported run cost | With $5 per fix |
|---|---|---:|---:|---:|
| High | 2025-08-23 | 198/225 | $29.0829 | $164.0829 |
| Medium | 2025-08-25 | 195/225 | $17.6930 | $167.6930 |

Source: [Aider Polyglot](https://aider.chat/docs/leaderboards/), benchmark commit `32faf82`, diff format. These historical totals do not establish current pricing, reliability or the identity of failed exercises. The calculations assume identical tasks across runs. The two rows alone cannot establish task identity.

To check the inputs, run `python3 verify_source.py`. This optional step fetches the pinned public leaderboard from GitHub. For an offline check, pass the local YAML path as an argument. The reader supports just the pinned record format.

Let **A** and **B** be the old and new pass counts over **N** tasks. An old pass that becomes a failure is a regression, **R**. A previous failure that now passes is a recovery, **G**.

```text
max(0, A − B) ≤ R ≤ min(A, N − B)
G = R + B − A
both passed = A − R
both failed = N − B − R
```

At the low end, all 27 old failures persist. At the high end, all 27 recover and 30 previously working cases fail. Every integer in between gives a valid table. These are possible counts, without probabilities.

## Two distinct costs

1. **Repair** costs the same for every remaining failure in either run. Switching saves $11.3899 − 3 × repair. At $3.796633… per repair the savings disappear. At $5 the candidate costs $3.6101 more.
2. **Triage** is an optional, additional one-time cost of investigating each regression. If repair is $2 and triage is $0.50, switching saves $5.3899 − $0.50 × R. It saves $0.3899 at 10 regressions and costs $0.1101 extra at 11.

![Savings turn negative at 11 regressions under the hypothetical triage assumptions](triage.svg)

The interactive study covers the first calculation. The CLI adds triage. Both use hypothetical labor costs. Neither estimates the probability of any pairing. Repeated runs and paired task IDs matter if the decision is close. Review critical failures separately, even when the arithmetic favors switching.

## Reuse

The original scripts, documentation and chart are available under the [MIT license](LICENSE). Aider maintains the upstream benchmark. No benchmark tasks, answers or full dataset are bundled. This independent analysis is maintained by A2A Crucible. AI tools assisted with the code and writing. The linked interactive study uses campaign labels, and the scripts send no usage data.

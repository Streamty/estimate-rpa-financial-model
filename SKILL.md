---
name: estimate-rpa-financial-model
description: Estimate and update an RPA financial model from cohort, campaign, lead, and order data. Use when the user asks for RPA, 投放RPA, 财务模型, 续费收入, 投放/非投放对比, 按期数或按月份汇总, UID去重, or writing these metrics to a Feishu/Lark Base.
---

# Estimate RPA Financial Model

Calculate a consistent financial model for overall, paid, and non-paid traffic. Deduplicate orders by UID, apply the user's paid-form denominator, estimate renewals, and optionally write results to Feishu Base.

## Workflow

1. Identify the reporting scope: one cohort, several completed cohorts, or a calendar month.
2. Exclude unfinished cohorts unless the user explicitly requests an in-progress estimate.
3. Read the true source fields:
   - Paid cost and paid form count from the advertising cost source.
   - Paid and non-paid example counts from the cohort source.
   - UID, amount, cohort, and paid/non-paid classification from the order source.
4. Deduplicate orders by UID inside the requested reporting scope.
5. Run `scripts/calculate_rpa.py` with normalized JSON input.
6. Present overall, paid, and non-paid columns using the formulas in `references/model-and-feishu-workflow.md`.
7. When updating Feishu Base, use the `lark-base` skill. Read the target records first and update matching period/data-type rows instead of creating duplicates.

## Input Rules

- Use the advertising department's paid form count for the paid denominator when provided.
- Overall denominator = paid form count + non-paid example count, unless the user explicitly supplies another overall denominator.
- Non-paid cost defaults to zero.
- A UID appearing in multiple cohorts counts once in a combined monthly scope.
- A UID whose cohort field contains the requested single cohort counts in that cohort.
- Stop and report a conflict if one UID has inconsistent amounts or both paid and non-paid classifications.
- Renewal estimate = unique order count x renewal rate x renewal unit price.

## Deterministic Calculation

Create an input JSON using the shape in `references/input-example.json`, then run:

```bash
python scripts/calculate_rpa.py input.json --pretty
```

Write output to a file when needed:

```bash
python scripts/calculate_rpa.py input.json --output result.json --pretty
```

The script returns raw values plus display-ready rounded values for:

- Cost and average cost
- Unique order count and revenue
- Conversion rate and current RPA
- Current profit/loss
- Estimated renewal income
- Post-renewal revenue, RPA, and profit/loss

## Feishu Base

Read `references/model-and-feishu-workflow.md` before reading or writing a Feishu Base. Never publish or commit real Base tokens, table IDs, authorization data, customer UIDs, or order details.

## Output

Default to a compact table with columns:

| 指标 | 整体数据 | 投放数据 | 非投放数据 |
|---|---:|---:|---:|

State the reporting scope, excluded unfinished cohorts, denominator differences, renewal assumptions, and whether UID deduplication was applied across cohorts.

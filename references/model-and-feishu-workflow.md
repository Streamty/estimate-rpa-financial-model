# RPA Model and Feishu Workflow

## Metric formulas

For each of overall, paid, and non-paid:

| Metric | Formula |
|---|---|
| Average cost | cost / denominator |
| Conversion rate | unique order count / denominator |
| Current RPA | unique order revenue / denominator |
| Current profit/loss | unique order revenue - cost |
| Estimated renewal income | unique order count x renewal rate x renewal unit price |
| Post-renewal revenue | unique order revenue + estimated renewal income |
| Post-renewal RPA | post-renewal revenue / denominator |
| Post-renewal profit/loss | post-renewal revenue - cost |

Default assumptions:

- Renewal rate: 50%
- Renewal unit price: 999
- Non-paid cost: 0

## Denominators

- Paid: use the advertising department's form count when available.
- Non-paid: use the non-paid example count from the cohort source.
- Overall: paid form count + non-paid example count.
- If the advertising form count differs from the Base paid-example count, use the advertising form count for paid and overall RPA. Preserve the difference in the note field.

## UID deduplication

1. Select all order rows belonging to the reporting scope.
2. Normalize UID to text.
3. Deduplicate by UID before counting orders or summing revenue.
4. For a multi-cohort month, count a UID once across all included cohorts.
5. For a single cohort, include a row when its cohort field contains that cohort.
6. Treat conflicting amount or paid/non-paid values for one UID as a data-quality error.

## Completed-period rule

Use the cohort operating end date, not merely the ad-spend date. Exclude a cohort whose operating end date is after the current date unless the user asks for a partial estimate.

## Feishu Base read sequence

Use the `lark-base` skill and `lark-cli base +...` shortcuts.

1. List source and target fields; do not guess names or IDs.
2. Read the advertising cost records: cohort, form count, total spend, operating dates.
3. Read cohort summary records: paid/non-paid example counts and total cohort count.
4. Search order records by cohort and select only UID, amount, cohort, and paid/non-paid classification.
5. Read target RPA records before writing.

## Target schema

Recommended stored fields:

- Reporting period
- Cohort
- Data type: overall / paid / non-paid
- Total cost
- Example/form count
- Average cost
- Unique order count
- Unique order revenue
- Conversion rate
- Current RPA
- Current profit/loss
- Renewal rate
- Renewal unit price
- Estimated renewal income
- Post-renewal revenue
- Post-renewal RPA
- Post-renewal profit/loss
- Notes

## Write sequence

1. Match existing records using reporting period or cohort plus data type.
2. Update matching records; create only missing records.
3. Write all three data types together.
4. Read the target records back and verify key values.
5. State which cohorts were excluded and why.

## Security

Never commit:

- Base tokens or URLs containing private identifiers
- Table, field, record, or view IDs from a real workspace
- Access tokens, refresh tokens, QR codes, cookies, or authorization output
- Real customer UIDs or order-level exports

Use placeholders and runtime configuration for all identifiers.

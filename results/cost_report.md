# Cost analysis

Prices used (USD per million tokens, claude-haiku-5-5, prompts ≤100K): input $0.1, output $0.5, cache write $0.125, cache read $0.01.

## Per query

| Round | Query | Thinking | Turns | Input | Output | Cache read | Cost (USD) |
|---|---|---|---|---|---|---|---|
| cold | What is the average payback in years of our 2026 batter… | False | 3 | 2,937 | 2,108 | 10,119 | $0.00145 |
| cold | How do our heat pump projects perform in cold climates,… | False | 3 | 3,288 | 1,677 | 10,119 | $0.00127 |
| cold | Which GreenGrid solar projects cost more per watt than … | True | 3 | 2,725 | 1,926 | 10,119 | $0.00134 |
| cold | What is net metering, and does our client FAQ say when … | False | 2 | 1,081 | 885 | 6,746 | $0.00062 |
| cold | Northwind Supply has both solar and battery projects wi… | True | 2 | 1,112 | 2,455 | 6,746 | $0.00141 |
| repeat | What is the average payback in years of our 2026 batter… | False | 2 | 853 | 1,044 | 6,746 | $0.00068 |
| repeat | How do our heat pump projects perform in cold climates,… | False | 2 | 1,361 | 1,734 | 6,746 | $0.00107 |
| repeat | Which GreenGrid solar projects cost more per watt than … | True | 3 | 2,851 | 1,625 | 10,119 | $0.00120 |
| repeat | What is net metering, and does our client FAQ say when … | False | 2 | 1,105 | 837 | 6,746 | $0.00060 |
| repeat | Northwind Supply has both solar and battery projects wi… | True | 3 | 2,748 | 2,391 | 10,119 | $0.00157 |

## Aggregate

| | Cost (USD) |
|---|---|
| Cold round (5 queries) | $0.00608 |
| Repeated round (5 queries) | $0.00511 |
| All 10 runs | $0.01119 |
| All 10 runs if caching were off (estimate) | $0.01878 |
| Average per query | $0.00112 |
| Projected 10,000 queries/month | $11.19 |

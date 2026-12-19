# Cache performance

Cache breakpoints: the system prompt and the last tool definition (`cache_control: ephemeral`), so the whole tools + system prefix is cached.

Hit rate = cache_read_tokens / (input_tokens + cache_read_tokens + cache_write_tokens).

| Round | Claude calls | Uncached input | Cache writes | Cache reads | Hit rate |
|---|---|---|---|---|---|
| Cold (first run) | 13 | 11,143 | 0 | 43,849 | **79.7%** |
| Repeated queries | 12 | 8,918 | 0 | 40,476 | **81.9%** |
| Total | 25 | 20,061 | 0 | 84,325 | **80.8%** |

## Per query

| Round | Query | Calls | Cache reads | Cache writes | Hit rate |
|---|---|---|---|---|---|
| cold | What is the average payback in years of our 2026 battery pro… | 3 | 10,119 | 0 | 77.5% |
| cold | How do our heat pump projects perform in cold climates, and … | 3 | 10,119 | 0 | 75.5% |
| cold | Which GreenGrid solar projects cost more per watt than our i… | 3 | 10,119 | 0 | 78.8% |
| cold | What is net metering, and does our client FAQ say when a cli… | 2 | 6,746 | 0 | 86.2% |
| cold | Northwind Supply has both solar and battery projects with us… | 2 | 6,746 | 0 | 85.8% |
| repeat | What is the average payback in years of our 2026 battery pro… | 2 | 6,746 | 0 | 88.8% |
| repeat | How do our heat pump projects perform in cold climates, and … | 2 | 6,746 | 0 | 83.2% |
| repeat | Which GreenGrid solar projects cost more per watt than our i… | 3 | 10,119 | 0 | 78.0% |
| repeat | What is net metering, and does our client FAQ say when a cli… | 2 | 6,746 | 0 | 85.9% |
| repeat | Northwind Supply has both solar and battery projects with us… | 3 | 10,119 | 0 | 78.6% |

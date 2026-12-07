# Kết quả bước 3 · đường tự do

| run | contract | mode | pass^1 | pass^k | format | prompt tok/call | tok/solved | label |
|---|---|---|---|---|---|---|---|---|
| base-custom-zero | custom | zero | 0.07 | 0.05 | — | 190 | 3792 | live |
| base-custom-few | custom | few | 0.17 | 0.15 | — | 563 | 3691 | live |
| base-sql-few | sql | few | 0.28 | 0.20 | 0.60 | 471 | 1781 | live |
| adapted-custom-zero | custom | zero | 0.37 | 0.05 | — | 190 | 661 | live |
| adapted-sql-few | sql | few | 0.00 | 0.00 | 0.00 | 471 | — | live |

```json
{
 "track": "free",
 "trained_contract": "custom",
 "bench": "custom_data/dev.jsonl",
 "data": "custom_data/train.jsonl",
 "model": "Qwen/Qwen3-0.6B",
 "best_base_prompt": "few",
 "k": 3,
 "n_items": 20,
 "shots": 4,
 "pass_k": {
  "base_best": 0.15,
  "adapted": 0.05
 },
 "mean_score": {
  "base_best": 0.1667,
  "adapted": 0.3667
 },
 "tokens_per_solved": {
  "base_best": 3691,
  "adapted": 661
 },
 "regression": {
  "contract": "sql",
  "base": 0.2,
  "adapted": 0.0,
  "delta": -0.2
 },
 "overlap": {
  "items": 20,
  "exact": 0,
  "near": 0,
  "same_group": 0,
  "examples": []
 }
}
```

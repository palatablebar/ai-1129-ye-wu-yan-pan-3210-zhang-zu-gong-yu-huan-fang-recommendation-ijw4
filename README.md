# 长租公寓换房推荐

公寓运营专员用它为已入住租客搜索可互换的房型与搬迁窗口。可入住时段、旧租约留出重叠、两户交换链和保证金差额。内置单据为确定性模拟数据，包含常规单据、边界单据和零结果单据。

```sh
docker compose up --build -d
docker compose exec -T app python -m stay_swap.cli replay normal
docker compose exec -T app python -m stay_swap.cli replay quote
docker compose exec -T app python -m stay_swap.cli replay reschedule
docker compose exec -T app python -m stay_swap.cli inspect unit_facets --case edge
docker compose exec -T app pytest -q
```

提供命令行及 HTTP 接口。 `http://127.0.0.1:18249/docs` 可查看离线接口索引，`/openapi.json` 提供完整接口描述。

- `GET /api/replay/normal` 回放默认单据。`edge` 和 `empty` 分别用于验证异常和零结果。
- `GET /api/replay/quote` 沿用原报价回放：门岗停办原交接日后重算同房可搬日。`reschedule` 验证改约净省补差。
- `GET /api/module/<模块目录名>` 返回模块证据。通过 `case_key` 指定样例。
- `POST /api/run` 接受与 `sample_data/cases.json` 任一单据同形的 JSON，可用 `prior_quotes` 携带原报价。
- `GET /api/export/normal.csv` 导出候选，`.json` 下载全链路证据，`.jsonl` 导出逐项决策（含 `quote` 记录）。

[业务规格](docs/SPEC.md) · [模块与回归清单](docs/DEPTH.md)

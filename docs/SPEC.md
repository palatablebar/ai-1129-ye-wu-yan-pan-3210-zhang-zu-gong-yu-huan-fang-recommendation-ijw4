# 长租公寓换房推荐业务规格

使用者为公寓运营专员。入口接收 JSON 单据，`name` 为单据名称，`query` 为可改写的业务搜索词。每次裁决携带从规范化请求计算的 `run_id`，同一请求重放时结果一致。`result_count` 是裁决返回的全部候选数量，接口 `limit` 只裁剪展示列表。`stages` 保留裁决明细。

租约日期为本地日，报道时间带时区并在 UTC 时点冻结。旧租约到期日可完成钥匙交接。维修区间为左闭右开。直接互换要求同一天完成双方迁入迁出，两户均不请求重叠。所有现金以人民币元表示，内部 Decimal 保留到分，重叠旧租金使用 ROUND_HALF_UP。排序使用申请预算作为独立尺度。 求解不会安排早于单据本地决策日的搬迁。`consent_until` 的互换同意和 `reservation_until` 的持留均按决策时间核验，等于截止时刻即失效。`required_features` 是双方必须满足的设施，`cash_limit` 是各自的交接现金上限。租客在当前快照登记于两套房源时隔离两条冲突。`handover_desk` 可配置工作日及强制值班、停办日，必须同时支持领钥匙和退钥匙。`proration_days` 可填写合同约定之月底数或 `calendar`，后者按真实自然月及闰年拆账。回执携带押金分录、闭店排除、双方付款门槛和分数拆项。

代码以项目随附单据为边界。先回放 `normal`，再验证 `edge` 与 `empty`。核对返回候选、拒绝原因和各环节保留的证据。

## 原报价replay

`prior_quotes`（也接受 `prior_quote`/`quotes`，可单条或列表）沿用上一轮给出的房源、交接日和补差。每条记录识别为：

- `unit`：原报价房源；同一房源不能登记两条。
- `move_day`（或 `handover_day`/`day`）：原交接日，必填。
- `top_up`：当时的补差；用于回显，不覆盖重算结果。
- `partner`：互换对方租客编号，用于判断互换同意是否过期。
- `quote_id`：原报价编号；缺省时按房源与交接日生成稳定编号。
- `truck.reschedule_fee_limit`（或顶层 `reschedule_fee_limit`）：已订搬家车的改期费上限；`truck.booked` 为假时视为零。

`swap_ticket` 阶段原样导出 `quotes` 与 `quoted_partners`。`deposit_reconcile` 会为每个可搬日计算一份押金分录（`day_options`），`relocation_rank` 再按当天补差逐日核对现金上限（`cash_limit`、`top_up_limit`，取较紧者；互换对方另按自己的 `cash_limit`）。判定顺序：

1. 原交接日仍在重算的可搬日内且当天补差在上限内，就按原报价兑现（`ORIGINAL_DATE_HELD`）。
2. 原日仍在可搬日内但超上限时，改选上限内可搬日（`ORIGINAL_DAY_OVER_CASH_LIMIT`）；完全没有可负担日则拒绝并把原报价记为超限。
3. 门岗规则使原日失效时，按重算日期改到最早可搬日并继续参与排序（`ORIGINAL_DATE_INVALID`）。没有可搬日则该房源按日期拒绝。
4. 原日可兑现但改期能少付补差：只有省下的补差严格大于搬家车改期费上限才改约（`RESCHEDULED_FOR_LOWER_TOP_UP`，附 `saving`/`fee_limit`/`net_saving`），否则守住原日。未报改期费上限时视为未知，不擅自改约。
5. 互换同意在决策时点已过期，原互换建议撤回（`SWAP_CONSENT_WITHDRAWN`）；房源不再进入候选，原报价仍可在 `quotes` 中查到。
6. 原报价房源未进入候选时，记 `QUOTE_UNIT_UNAVAILABLE`（附召回或时间链原因）或 `QUOTE_UNIT_NOT_RECALLED`。

每条建议带 `day_options`，逐日列出补差、对方补差、是否在上限内和 `limit_reason`。`run_id` 只由规范化请求计算，同一单据重跑给出相同建议与相同 `quotes`。新增内置单据 `quote`（门岗停办原交接日）与 `reschedule`（改约少付补差）可供回放。

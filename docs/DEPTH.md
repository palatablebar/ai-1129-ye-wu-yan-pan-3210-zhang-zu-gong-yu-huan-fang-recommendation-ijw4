# 长租公寓换房推荐深度登记

- 领域：AI/ML - 搜索与推荐
- 规模：小型
- 使用者与场景：公寓运营专员为已入住租客搜索可互换的房型与搬迁窗口。

## 功能模块

| 模块 | 使用者动作 | 入口 | 核心文件 | 测试 |
|---|---|---|---|---|
| M1 换房需求受理 | 规范化租客、现居单元、互换同意和搬迁区间 | `GET /api/module/swap_ticket` | `src/stay_swap/swap_ticket/intake.py` `src/stay_swap/swap_ticket/service.py` `src/stay_swap/swap_ticket/contracts.py` | `tests/test_swap_ticket.py` |
| M2 租约时点台账 | 解析当前可知的房屋租约、押金和保留状态 | `GET /api/module/lease_events` | `src/stay_swap/lease_events/state.py` `src/stay_swap/lease_events/service.py` `src/stay_swap/lease_events/contracts.py` | `tests/test_lease_events.py` |
| M3 可达房源召回 | 计算房屋属性和地区相关性，硬过滤双向可入住资格 | `GET /api/module/unit_facets` | `src/stay_swap/unit_facets/recall.py` `src/stay_swap/unit_facets/service.py` `src/stay_swap/unit_facets/contracts.py` | `tests/test_unit_facets.py` |
| M4 搬迁交换时间链 | 对齐两份租约、房源交接日与电梯维护时段 | `GET /api/module/move_chain` | `src/stay_swap/move_chain/logistics.py` `src/stay_swap/move_chain/service.py` `src/stay_swap/move_chain/contracts.py` | `tests/test_move_chain.py` |
| M5 保证金差额核对 | 计算可携押金、账面补差、重叠租期与互换双方账目 | `GET /api/module/deposit_reconcile` | `src/stay_swap/deposit_reconcile/settle.py` `src/stay_swap/deposit_reconcile/service.py` `src/stay_swap/deposit_reconcile/contracts.py` | `tests/test_deposit_reconcile.py` |
| M6 换房候选优先级 | 把适配、等待与现金占用匹配为可执行排序和排除明细 | `GET /api/module/relocation_rank` | `src/stay_swap/relocation_rank/priorities.py` `src/stay_swap/relocation_rank/requote.py` `src/stay_swap/relocation_rank/service.py` `src/stay_swap/relocation_rank/contracts.py` | `tests/test_relocation_rank.py` `tests/test_prior_quotes.py` |

## 陷阱登记

| TRAP | 现象 | 朴素实现会怎样 | 本项目处理 | 处理位置 | 测试 |
|---|---|---|---|---|---|
| TRAP-42 | 未来解除租约导致错误推荐 | 尚未获知的腾空使历史结果越权 | 只读已报告状态再取最高修订 | `src/stay_swap/lease_events/state.py` | `tests/test_lease_events.py::test_future_vacancy_release_does_not_appear_in_historical_lease` |
| TRAP-23 | 碰到维修区间终点 | 半开关停区间的最后一天误扣 | 用 [start,end) 比较实际占用 | `src/stay_swap/move_chain/logistics.py` | `tests/test_move_chain.py::test_blackout_last_day_is_exclusive` |
| TRAP-53 | 追加房源导致已有候选分数漂移 | 候选集归一化触发不可解释分数变化 | 采用单申请预算和单房源数据设尺度 | `src/stay_swap/relocation_rank/priorities.py` | `tests/test_relocation_rank.py::test_single_move_score_invariant_to_other_alternatives` |
| TRAP-25 | 管理员录入冲突租约同一修订 | 按写入先后任取房源状态 | 有冲突的最高修订隔离 | `src/stay_swap/lease_events/state.py` | `tests/test_lease_events.py::test_duplicate_version_conflicts_quarantine_both` |
| TRAP-43 | 免租预算恰为零 | 用租金预算直接归一押金和租金导致除零 | 使用独立申请租金尺度，最少一元，并保留评分拆解 | `src/stay_swap/relocation_rank/priorities.py` | `tests/test_relocation_rank.py::test_scoring_parts_reconcile_and_cash_budget_uses_finite_floor` |
| TRAP-61 | 沿用原报价锁死已失效的交接日 | 原日被门岗停办仍照发建议 | 原日不在重算可搬日时改到最近可搬日并继续排序，仅无日可搬才拒绝 | `src/stay_swap/relocation_rank/requote.py` | `tests/test_prior_quotes.py::test_closed_desk_moves_quote_to_next_open_day_and_stays_ranked` |
| TRAP-62 | 只按整套候选的补差核对现金上限 | 部分可搬日其实超上限仍被推荐 | 逐日按当天补差核对 `cash_limit`/`top_up_limit` 与对方上限 | `src/stay_swap/relocation_rank/requote.py` | `tests/test_prior_quotes.py::test_original_day_over_cap_reschedules_into_cap` |
| TRAP-63 | 见便宜就改约忽略搬家车改期费 | 省下的补差还不够付改期费 | 只有净省补差严格为正才改约，未知改期费上限时守住原日 | `src/stay_swap/relocation_rank/requote.py` | `tests/test_prior_quotes.py::test_reschedule_only_when_saving_beats_truck_change_fee_cap` |

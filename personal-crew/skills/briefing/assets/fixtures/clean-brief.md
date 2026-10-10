Morning brief 2026-07-28  (Europe/Lisbon)

First thing today
- Finish the retry-budget change before the 14:00 review; it is the only
  blocker on the release branch.

Today
- 14:00-15:00 release review. Prep: the P99 numbers from 2026-07-27.
- 16:30 1:1. No prep needed.

Needs a reply
- Dana is blocked on the deploy window; she needs a yes or no today.
- Raj asked for the alarm-mute confirmation, due 2026-07-29.

Research worth your time
- Speculative decoding with a 1B drafter reports 2.1x throughput on 70B
  serving, but only above batch 8 — below that it loses to plain batching,
  so it does not help interactive traffic (arxiv.org/abs/2607.11111,
  as of 2026-07-27).

Shipped
- vLLM 0.9.4 changes the default KV cache block size from 16 to 32, which
  raises memory use about 8% on short-context workloads unless you set it
  back (github.com/vllm-project/vllm/releases, as of 2026-07-27).

Industry
- A provider dropped its long-context price 40% but capped throughput at
  20 requests a minute, so the cheaper tier costs more per hour of real
  work for batch jobs (as of 2026-07-27, provider pricing page).

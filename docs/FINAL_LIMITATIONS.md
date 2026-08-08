# ApexFlow Final Limitations

In accordance with institutional research standards, this document explicitly outlines the limitations of the ApexFlow simulation environment.

## 1. No Real Order Submission
ApexFlow is a **strictly simulated research platform**.
- It does not contain authenticated API integrations for submitting real live orders to any venue (e.g., Binance, Coinbase).
- Consequently, real-world exchange rate limits, WebSocket disconnects during volatile periods, and true network colocation advantages are modeled theoretically, not empirically observed in production.

## 2. Queue Uncertainty
L2 Market-By-Price data fundamentally obfuscates individual order queue position.
- ApexFlow employs mathematically conservative models (`RiskAverseQueue`) to approximate fill probabilities based on depth exhaustion. 
- However, without full L3 Market-By-Order data (MBO) or actual exchange matching-engine feedback, true adverse selection and exact queue rank remain probabilistic estimates, yielding an inherent margin of error in strategy PnL.

## 3. Synthetic ETP Pricing
The Fair-Value calculations (M3) for synthetic ETP baskets (e.g., BTC/ETH) assume frictionless cross-venue weighting and instantaneous oracle price observation. Real-world structural tracking error caused by network latency differentials across disparate exchanges is modeled deterministically but cannot fully capture the chaotic reality of live fragmented liquidity.

## 4. Latency Assumptions
While the M7 Latency Simulator meticulously injects causal delays and standard jitter into the event pipeline, it cannot perfectly replicate the micro-bursts and hardware-level packet drops experienced by real NICs under extreme market volume spikes. Claims regarding profitability at sub-millisecond latencies are bounded by the statistical limits of the replay engine.

## Conclusion
ApexFlow represents a highly rigorous, causal, and logically sound environment for evaluating HFT strategies. However, simulated theoretical edge does not guarantee live execution profitability.

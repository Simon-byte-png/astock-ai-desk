# 躬行 Praxis (`astock-ai-desk`)

English | [简体中文](./README_CN.md)

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](./LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)

A paper-trading training desk for young investors learning judgment: write reasons, seek counter-evidence, simulate decisions, and review cognitive habits — without connecting to a broker or placing real orders.

## Quickstart

Python 3.10+; no third-party Python dependencies:

```bash
cd astock-desk
python3 server.py
```

Open `http://127.0.0.1:8000`. Market data, search, backtests, and the paper portfolio work without model keys.

Optional AI features:

```bash
export DEEPSEEK_API_KEY="..."
export STEP_API_KEY="..."
python3 server.py
```

## Core features

- Paper portfolio with virtual cash, holdings valuation, “three soul questions”, emotion log, and full decision journal
- Research committee: fundamental / technical / sentiment lenses; chief officer summarizes consensus, disagreement, and open questions — no buy range, target price, or stop loss
- Bull/bear court: five arguments each side, one planted logical flaw; answers revealed only after the user grades
- Concept cards stored in the browser; review letters that cite the user’s own wording
- Teaching backtests for MA / MACD / RSI vs buy-and-hold
- Multi-source A-share quotes (Tencent / East Money / Sina) with an explicit classroom snapshot fallback when the network is down

## Layout

Application code lives under `astock-desk/` (see also [`astock-desk/README.md`](./astock-desk/README.md)):

| Path | Role |
| --- | --- |
| `astock-desk/server.py` | stdlib HTTP API + SSE |
| `astock-desk/lib/` | market, backtest, LLM, agents, portfolio |
| `astock-desk/web/` | native HTML/CSS/JS UI |
| `astock-desk/scripts/build_snapshot.py` | classroom snapshot builder |
| `Dockerfile` | deploys `astock-desk/` contents |

## Boundaries

- Education and simulation only — not investment advice; quotes and model output can be wrong.
- Never write API keys into source. `GET /api/diag` checks connectivity without returning key fragments.
- Not a matching engine: fills use the current quote; no slippage, limit-up queue, or T+1 realism.
- Optional env overrides: `DEEPSEEK_MODEL_FAST`, `DEEPSEEK_MODEL_STRONG`, `STEP_MODEL_BACKUP`, `STEP_MODEL_TTS`, `ASTOCK_DATA_DIR`.

## License

MIT. See [LICENSE](./LICENSE).

# 躬行 Praxis (`astock-ai-desk`)

English | [简体中文](./README_CN.md)

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](./LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)

A paper-trading training desk for young investors learning judgment: write reasons, seek counter-evidence, simulate decisions, and review cognitive habits — without connecting to a broker or placing real orders.

![Praxis Paper-Trading Desk Preview](./docs/assets/preview-desk.png)

## Quickstart

Python 3.10+; no third-party Python dependencies. From the **repository root**:

```bash
python3 run.py
```

Open `http://127.0.0.1:8000`. Options: `python3 run.py --host 127.0.0.1 --port 8000 --open` (see `python3 run.py --help`).

Market data, search, backtests, and the paper portfolio work without model keys. Copy [`.env.example`](./.env.example) for the full list of supported environment variables (leave secrets empty in git).

Equivalent classic entry (still supported):

```bash
cd astock-desk
python3 server.py
```

Optional AI features:

```bash
export DEEPSEEK_API_KEY="..."
export STEP_API_KEY="..."
python3 run.py
```

Docker (unchanged):

```bash
docker build -t astock-ai-desk .
docker run --rm -p 8000:8000 astock-ai-desk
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
| `run.py` | root one-command launcher |
| `.env.example` | env var template (no real secrets) |
| `astock-desk/server.py` | stdlib HTTP API + SSE |
| `astock-desk/lib/` | market, backtest, LLM, agents, portfolio |
| `astock-desk/web/` | native HTML/CSS/JS UI |
| `astock-desk/scripts/build_snapshot.py` | classroom snapshot builder |
| `Dockerfile` | deploys `astock-desk/` contents |
| `.github/workflows/ci.yml` | unittest on Python 3.10 / 3.12 / 3.13 |

## Boundaries

- Education and simulation only — not investment advice; quotes and model output can be wrong.
- Never write API keys into source. `GET /api/diag` checks connectivity without returning key fragments.
- Not a matching engine: fills use the current quote; no slippage, limit-up queue, or T+1 realism.
- Optional env overrides: `DEEPSEEK_MODEL_FAST`, `DEEPSEEK_MODEL_STRONG`, `STEP_MODEL_BACKUP`, `STEP_MODEL_TTS`, `ASTOCK_DATA_DIR`, `HOST`, `PORT` (see `.env.example`).

## License

MIT. See [LICENSE](./LICENSE).

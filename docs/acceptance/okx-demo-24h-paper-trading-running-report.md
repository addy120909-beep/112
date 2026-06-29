# OKX Demo 24H Paper Trading Test - Running Report

Status: `RUNNING_OKX_DEMO_24H_PAPER_TRADING_TEST`

This is a running-state report, not the final 24 hour acceptance report.

## Summary

The OKX demo-only 24 hour paper trading test was started on 2026-06-29 at 05:37:57 local time.

The runner is using OKX simulated trading only. It is allowed to place virtual/demo orders and observe demo fills. It is not using live trading.

The final 24 hour acceptance decision must wait until the run reaches its target duration.

## Runtime

| item | value |
| --- | --- |
| run name | `OKX_DEMO_24H_PAPER_TRADING_TEST` |
| status | `running` |
| PID | `8636` |
| duration target | `86400` seconds |
| poll seconds | `15.0` |
| strategy profile | `learning_sampler` |
| expected completion | 2026-06-30 05:37:57 local time |

## Safety Mode

| item | value |
| --- | --- |
| OKX demo only | YES |
| OKX simulated trading | YES |
| required header | `x-simulated-trading: 1` |
| real trading disabled | YES |
| live execution | NO |
| approved for live | NO |
| UI read-only | YES |
| UI mutation requests | NO |

## Gate Check

| check | result |
| --- | --- |
| credential source | `OKX_API_* mapped demo-only by explicit user confirmation` |
| balance endpoint | `/api/v5/account/balance` |
| balance result code | `0` |
| account config endpoint | `/api/v5/account/config` |
| account config result code | `0` |
| OKX raw posMode | `long_short_mode` |
| normalized position mode | `long_short` |

The first hard-coded `net` attempts were stopped after validating the project-owned PID command line. The successful run now uses the account-reported `long_short_mode`.

## Demo Order Evidence

As of the 2026-06-29 05:39:01 sample:

| event | count |
| --- | ---: |
| `leverage_set` | 2 |
| `order` | 2 |
| `fill` | 35 |
| `position_opened` | 2 |
| `position_heartbeat` | 3 |

Example observed demo-only events:

- BTC-USDT-SWAP demo open order was sent and filled.
- ETH-USDT-SWAP demo open order was sent and filled.
- OKX reported demo positions with `posSide` values `long` and `short`.

## Files

| artifact | path |
| --- | --- |
| runtime state | `runtime/okx_demo_24h_paper_trading_state.json` |
| samples | `reports/okx_demo_24h/samples.jsonl` |
| start evidence | `reports/okx_demo_24h/okx_demo_24h_start_20260629-053757.json` |
| strategy events | `策略交易日志/events.jsonl` |
| stdout log | `reports/okx_demo_24h/okx_demo_24h_20260629-053757.stdout.log` |
| stderr log | `reports/okx_demo_24h/okx_demo_24h_20260629-053757.stderr.log` |

## Tests Run

| command | result | notes |
| --- | --- | --- |
| `python -m py_compile scripts\run_okx_demo_autotrader_3d.py scripts\run_okx_demo_24h_paper_trading_test.py scripts\sample_okx_demo_24h_paper_trading_test.py scripts\stop_okx_demo_24h_paper_trading_test.py src\trading_system\execution\okx_client.py` | PASS | changed scripts/modules compile |
| `python -m unittest tests.test_okx_client` | PASS | 9 tests OK |
| `python -B scripts\sample_okx_demo_24h_paper_trading_test.py` | PASS | PID 8636 running; demo order/fill events observed |
| `git status --short` | NOT RUN | `git` is not available in the current PATH |

## Safety Confirmation

| item | result |
| --- | --- |
| real orders placed | NO |
| OKX real order path called | NO |
| OKX demo order path called | YES |
| every OKX request forced `x-simulated-trading: 1` | YES |
| Python Trade Engine live execution called | NO |
| UI issued commands | NO |
| PySide POST `/events` | NO |
| PySide mutation requests | NO |
| learning promoted live strategy | NO |
| strategy approved for live | NO |
| demo orders displayed/recorded as demo-only evidence | YES |

## Current Decision

`RUNNING_OKX_DEMO_24H_PAPER_TRADING_TEST`

The run is active and has successfully produced OKX demo-only virtual orders and fills. It is not accepted as a 24 hour completion yet.

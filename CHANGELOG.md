# Changelog

All notable changes to `speedtest-ng-marketplace` are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-12-30

### Added

- Initial **Home Assistant Marketplace (2026.11+) / HACS** custom integration (`speedtest_ng`) powered by [`speedtest-ng`](https://pypi.org/project/speedtest-ng/) `3.3.0` via the non-colliding `speedtest_ng` namespace (safe to co-install alongside built-in `speedtestdotnet`).
- Native `asyncio` coordinator injecting Home Assistant's shared `aiohttp.ClientSession`, supporting raw TCP (`:8080`) with automatic HTTP fallback, dynamic multi-stream scaling, and safe cancellation.
- Nine sensors: `download`, `upload`, `ping`, `jitter`, `loaded_ping_download`, `loaded_ping_upload`, `packet_loss` (disabled by default), `protocol`, and `server` (disabled by default).
- On-demand `Run speed test` button entity (`button.speedtest_net_ng_run_speed_test`).
- Full Options flow for server selection (`*Auto Detect` or specific server), protocol (`auto`, `tcp`, `http`), scan interval (`15`-`1440` minutes), and manual-only mode.
- Privacy-safe Diagnostics (omitting `client` IP/ISP/location and redacting `ip`, `isp`, `lat`, `lon`).
- Local `brand/icon.png` (`256x256`) and `brand/icon@2x.png` (`512x512`) assets and resolved translations in `en`, `es`, `fr`, `de`, and `pt`.
- GitHub Actions workflows for `CI` (Ruff, mypy strict, pytest with >= 95% branch coverage on Python 3.14), `Validate` (HACS + Hassfest with zero ignores), and `Release Asset` (`speedtest_ng.zip`).

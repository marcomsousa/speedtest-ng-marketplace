# Speedtest.net NG

[![Validate](https://github.com/marcomsousa/speedtest-ng-marketplace/actions/workflows/validate.yml/badge.svg)](https://github.com/marcomsousa/speedtest-ng-marketplace/actions/workflows/validate.yml)
[![CI](https://github.com/marcomsousa/speedtest-ng-marketplace/actions/workflows/ci.yml/badge.svg)](https://github.com/marcomsousa/speedtest-ng-marketplace/actions/workflows/ci.yml)
[![Release Asset](https://github.com/marcomsousa/speedtest-ng-marketplace/actions/workflows/release.yml/badge.svg)](https://github.com/marcomsousa/speedtest-ng-marketplace/actions/workflows/release.yml)
[![GitHub Release](https://img.shields.io/github/v/release/marcomsousa/speedtest-ng-marketplace?logo=github)](https://github.com/marcomsousa/speedtest-ng-marketplace/releases)
[![GitHub Downloads](https://img.shields.io/github/downloads/marcomsousa/speedtest-ng-marketplace/total?logo=github)](https://github.com/marcomsousa/speedtest-ng-marketplace/releases)
[![Active Installs](https://img.shields.io/badge/dynamic/json?color=41BDF5&logo=home-assistant&logoColor=white&label=Active%20installs&query=%24.speedtest_ng.total&url=https%3A%2F%2Fanalytics.home-assistant.io%2Fcustom_integrations.json)](https://analytics.home-assistant.io/custom_integrations.json)
[![Home Assistant 2026.3+](https://img.shields.io/badge/Home%20Assistant-2026.3%2B-41BDF5?logo=home-assistant&logoColor=white)](hacs.json)
[![IoT Class: Cloud Polling](https://img.shields.io/badge/IoT%20Class-Cloud%20Polling-41BDF5?logo=home-assistant&logoColor=white)](custom_components/speedtest_ng/manifest.json)
[![speedtest-ng](https://img.shields.io/pypi/v/speedtest-ng?label=speedtest-ng&logo=pypi&logoColor=white)](https://pypi.org/project/speedtest-ng/)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![Checked with mypy](https://www.mypy-lang.org/static/mypy_badge.svg)](https://mypy-lang.org/)
[![Last Commit](https://img.shields.io/github/last-commit/marcomsousa/speedtest-ng-marketplace)](https://github.com/marcomsousa/speedtest-ng-marketplace/commits/main)
[![License: Apache-2.0](https://img.shields.io/github/license/marcomsousa/speedtest-ng-marketplace)](LICENSE)

Next-generation **Home Assistant Marketplace / HACS** custom integration (`speedtest_ng`) for Gigabit+ Speedtest.net bandwidth, jitter, packet loss, and bufferbloat (loaded latency) monitoring, powered by [`speedtest-ng`](https://github.com/marcomsousa/speedtest-ng).

## Why NG?

Home Assistant Core's built-in `speedtestdotnet` integration still relies on archived `speedtest-cli==2.1.3` (blocking `urllib` + threads, 10 KB reads, stale XML server lists, and `1,800,000 ms` penalty pings).

**Speedtest.net NG** upgrades the experience end to end:

- **Native `asyncio` + shared `ClientSession`** — Runs directly on Home Assistant's event loop via `async_get_clientsession(hass)` without executor thread-pool blocking.
- **Raw TCP (`:8080`) + automatic HTTP fallback** — Speaks the clean-room `OoklaServer` TCP protocol with dynamic multi-stream scaling and trimmed-mean estimation for accurate Gigabit+ fiber throughput, transparently falling back to keep-alive HTTPS when port `8080` is blocked.
- **Jitter, bufferbloat & packet loss** — Reports idle jitter, download/upload loaded latency (`loaded_ping_download` / `loaded_ping_upload`), packet loss, active transport protocol, and server details alongside download, upload, and ping.
- **Conflict-free co-installation** — Uses domain `speedtest_ng` and imports strictly from the non-colliding `speedtest_ng` Python namespace, so it can safely coexist with the built-in `speedtestdotnet` integration (and `speedtest-ng` also retains the drop-in `speedtest` shim for future Core upgrades).
- **On-demand button & flexible Options** — Trigger tests anytime with the **Run speed test** button, or configure server selection (`*Auto Detect` or specific server), protocol (`auto`, `tcp`, `http`), scan interval (`15–1440 min`), and manual-only mode right in the UI.
- **Privacy-safe Diagnostics** — Exports library version, options, server count, and test metrics while omitting `client` IP/ISP/location data and redacting sensitive keys.

## Compatibility

- **Home Assistant:** `2026.3.0` or newer (including Home Assistant 2026.11+ built-in **Marketplace**).
- **Network:** Connects over HTTPS (`443`) to Speedtest.net APIs and prefers raw TCP (`8080`) to the selected `OoklaServer` with automatic HTTPS fallback.

## Installation

### Home Assistant Marketplace (2026.11+) / HACS (Custom Repository)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=marcomsousa&repository=speedtest-ng-marketplace&category=integration)

1. Open **Settings → Marketplace** (or **HACS** on Home Assistant < 2026.11).
2. Open the overflow menu (**⋮**) → **Custom repositories**.
3. Add `https://github.com/marcomsousa/speedtest-ng-marketplace` with category **Integration**.
4. Search for **Speedtest.net NG** and click **Download**.
5. **Restart Home Assistant**.
6. Go to **Settings → Devices & services → Add integration**, search for **Speedtest.net NG**, and confirm setup.

### Manual Installation

1. Copy `custom_components/speedtest_ng` into your Home Assistant `config/custom_components/` directory.
2. Restart Home Assistant.
3. Add **Speedtest.net NG** via **Settings → Devices & services**.

## Entities Provided

| Entity | Platform | Device Class | Category | Default | Description |
|---|---|---|---|---|---|
| **Download** | `sensor` | `data_rate` (`Mbit/s`) | Primary | Enabled | Download throughput with server metadata, `bytes_received`, and `protocol`. |
| **Upload** | `sensor` | `data_rate` (`Mbit/s`) | Primary | Enabled | Upload throughput with server metadata, `bytes_sent`, and `protocol`. |
| **Ping** | `sensor` | `duration` (`ms`) | Primary | Enabled | Unloaded round-trip latency with server metadata, `server_distance`, and `protocol`. |
| **Jitter** | `sensor` | `duration` (`ms`) | Primary | Enabled | Mean consecutive RTT variation (jitter). |
| **Loaded ping (download)** | `sensor` | `duration` (`ms`) | Diagnostic | Enabled | Average latency measured during the download transfer (bufferbloat). |
| **Loaded ping (upload)** | `sensor` | `duration` (`ms`) | Diagnostic | Enabled | Average latency measured during the upload transfer (bufferbloat). |
| **Packet loss** | `sensor` | — (`%`) | Diagnostic | Disabled | Percentage of lost latency probes during server selection. |
| **Protocol** | `sensor` | `enum` (`tcp`, `http`) | Diagnostic | Enabled | Active transfer transport protocol used for the last test. |
| **Server** | `sensor` | — | Diagnostic | Disabled | Selected test server (`Sponsor (Name)`) with server metadata attributes. |
| **Run speed test** | `button` | — | Primary | Enabled | Triggers an immediate on-demand speed test. |

## Learn More

For a deeper look at how the raw TCP protocol, bufferbloat measurement, and HTTP fallback work, read the technical deep-dive: [Speedtest.net NG for Home Assistant](https://www.gaap.dev/posts/speedtest-ng-home-assistant/).

## Development

```bash
uv sync --all-groups
uv run ruff check --no-fix .
uv run ruff format --check .
uv run mypy custom_components tests
uv run pytest
```

## Credits

- Powered by [`marcomsousa/speedtest-ng`](https://github.com/marcomsousa/speedtest-ng), an independent continuation of Matt Martz's [`sivel/speedtest-cli`](https://github.com/sivel/speedtest-cli).
- Inspired by Home Assistant Core's built-in `speedtestdotnet` integration.
- Maintained by [@marcomsousa](https://github.com/marcomsousa) under the Apache License 2.0.

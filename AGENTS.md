# `speedtest-ng-marketplace` — Agent & Engineering Guide (`AGENTS.md`)

## 1. Repository Overview

- **Integration:** `speedtest_ng` (*Speedtest.net NG*), a **Home Assistant Marketplace (2026.11+) / HACS** custom integration.
- **Underlying Library:** [`marcomsousa/speedtest-ng`](https://github.com/marcomsousa/speedtest-ng) (imported strictly via the non-colliding `speedtest_ng` namespace to avoid shadowing Home Assistant Core's built-in `speedtestdotnet` / legacy `speedtest-cli`).
- **Minimum Home Assistant Version:** `2026.3.0` (supports local `brand/` icons).

## 2. Key Architecture & Invariants

- **Strict import isolation:** `custom_components/speedtest_ng/` must only import `speedtest_ng`, never bare `speedtest` (enforced by `tests/test_metadata.py`).
- **`manifest.json` key order:** `"domain"`, `"name"`, then all remaining keys strictly alphabetical (enforced by Hassfest and `tests/test_metadata.py`). Keep `"version"` in sync with `pyproject.toml` and `"requirements"` pinned to the published PyPI `speedtest-ng` release.
- **`hacs.json`:** Uses `zip_release: true`, `filename: "speedtest_ng.zip"`, `homeassistant: "2026.3.0"`. Do not add deprecated `render_readme`.
- **Translations:** Resolved strings (zero `[%key:...]` refs) with identical leaf key sets and `{placeholder}` tokens across `strings.json` and `translations/{de,en,es,fr,pt}.json`.
- **Platforms:** `button.py` (`PARALLEL_UPDATES = 0`) and `sensor.py` (`PARALLEL_UPDATES = 0`).
- **Diagnostics:** Recursively convert tuples to lists (`_json_safe`) before calling `async_redact_data` (`ip`, `isp`, `lat`, `lon` redacted; `client` omitted).
- **Brand assets:** Exact `256x256` (`brand/icon.png`) and `512x512` (`brand/icon@2x.png`) PNGs; zero `[WARNING] [BRAND_IMAGES]` in Hassfest.

## 3. Verification Commands (Always use `uv`)

```bash
uv sync --all-groups
uv run ruff check --no-fix .
uv run ruff format --check .
uv run mypy custom_components tests
uv run pytest
```

## 4. Release Ordering

1. Verify `Validate` (`HACS Validation` + `Hassfest Validation`, zero `ignore` keys) and `CI` pass green on `main` **before** publishing a GitHub Release.
2. Publish a full GitHub Release matching `manifest.json` `"version"` (`release.yml` builds and uploads `speedtest_ng.zip`).

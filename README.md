# TrackViewer

A Raspberry Pi record-stand project that listens through a microphone, identifies a track and displays artwork in a browser.

## Handoff 12/13 · 2026

**Last owner update.** The physical stand remains unfinished. The [roadmap](ROADMAP.md) records software progress.

**Progress.** The spectrum display now reads `FFT_DIVISOR` through [settings](trackviewer/config.py). The default is 256. The Pi preset uses 64 to show larger bars on quieter microphones. The changed Python modules passed a syntax check.

**Resume.** Follow the [runtime guide](docs/02-runtime-setup.md). Check the active `.env` against [.env.pi](.env.pi), then try quiet and loud passages on the actual microphone. Use a positive divisor. A smaller value raises the bars. The hardware and audio path were not tested during handoff.

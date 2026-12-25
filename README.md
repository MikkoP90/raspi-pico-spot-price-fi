# raspi-pico-spot-price-fi

Shows the current total price of electricity in Finland, in c/kWh, on a
Raspberry Pi Pico W with a Waveshare Pico-8SEG-LED display.

**Status:** being rebuilt according to [docs/PLAN.md](docs/PLAN.md). The new code
does not drive the device yet.

## Layout

| Path | Contents |
|---|---|
| `src/` | Code for the Pico W |
| `tests/` | Tests that run on a computer |
| `docs/PLAN.md` | Decisions, design and milestones |
| `spot-app-public.py`, `Pico-8SEG-LED.py`, `mp-code-samples` | The original scripts, kept until they are replaced |

## Development

```sh
python -m venv .venv
. .venv/bin/activate
pip install -r requirements-dev.txt
ruff check .
pytest
```

## Settings

Copy `src/config.example.py` to `src/config.py` and fill in your Wi-Fi details
and prices.

## Hardware

Set up the MicroPython base image as described in the "Pico Quick Start" section
of the [Waveshare Pico-8SEG-LED wiki](https://www.waveshare.com/wiki/Pico-8SEG-LED).

## Resources

- [Get started with Pico W](https://projects.raspberrypi.org/en/projects/get-started-pico-w/2)
- [Connecting to the internet with Pico W](https://datasheets.raspberrypi.com/picow/connecting-to-the-internet-with-pico-w.pdf)
- [spot-hinta.fi](https://spot-hinta.fi/) and its [API](https://api.spot-hinta.fi/swagger/ui)
- [porssisahko.net API](https://porssisahko.net/api)
- [sahko.tk](https://sahko.tk/)

## License

[MIT](LICENSE)

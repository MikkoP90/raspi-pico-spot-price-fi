# raspi-pico-spot-price-fi

Shows the current total price of electricity in Finland, in c/kWh, on a
Raspberry Pi Pico W with a Waveshare Pico-8SEG-LED display.

**Status:** the code in `src/` is written and tested on a computer, but **has not
yet run on a board**. See [docs/PLAN.md](docs/PLAN.md).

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

## Install on the Pico W

1. Put MicroPython for the **Pico W** on the board
   ([instructions](https://projects.raspberrypi.org/en/projects/get-started-pico-w/2)).
2. Copy `src/wifi_access.example.py` to `src/wifi_access.py` and fill in your
   Wi-Fi details. Git ignores this file.
3. Check your prices in `src/config.py`. While testing, set `WATCHDOG = False`.
4. Copy the files to the board and restart it:

   ```sh
   pip install mpremote
   mpremote cp src/*.py :
   mpremote reset
   ```

The display shows `----` while starting, then the total price in c/kWh. `Err`
means there is no current price. To see the log, run `mpremote` and press Ctrl-D.

When it works, set `WATCHDOG = True` and copy `config.py` again.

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

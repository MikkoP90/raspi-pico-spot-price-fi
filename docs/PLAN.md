# Project plan: spot price display on Pico W

Status, 25 December 2026: the code is written and tested on a computer, but has
not run on a board.

## Goal

A Raspberry Pi Pico W with a Waveshare Pico-8SEG-LED shows what one kWh costs
right now, and keeps doing so unattended from power-on.

## Decisions

| Topic | Decision |
|---|---|
| Value shown | Total in c/kWh: spot + retailer margin + transfer fee + electricity tax, VAT included |
| Price resolution | 15 minutes |
| Price source | Two APIs: spot-hinta.fi as primary, porssisahko.net as fallback |
| Scope | A reliable display only |
| Retailer margin | 0.5 c/kWh, VAT included |
| Transfer fee | 3.09 c/kWh, VAT included, same price all day and all year |
| Price area | Finland only |

Out of scope for now: upcoming prices, cheapest-hour hints, relay control, a web
settings page.

## Design

### Files

```
src/
  main.py            start-up and main loop
  config.py          prices and other settings
  wifi_access.example.py  template; copy to wifi_access.py (git-ignored)
  display.py         8-segment driver
  formatting.py      price to display digits
  prices.py          the two API clients
  tariff.py          price calculation
tests/               run on a computer with Python, no board needed
```

`tariff.py`, `formatting.py` and the parsing functions do not touch hardware, so
they can be tested on a computer.

### Price calculation

```
total = spot_incl_vat + margin + transfer_fee + electricity_tax     (all c/kWh)
```

| Setting | Default | Note |
|---|---|---|
| `margin` | 0.5 | VAT included |
| `transfer_fee` | 3.09 | VAT included, flat rate |
| `electricity_tax` | 2.917875 | 2.325 before VAT, 25.5 % VAT, from 1 April 2026 ([Caruna](https://caruna.fi/en/news/strategic-stockpile-fee-included-electricity-tax-will-increase-1-april-2026)) |

### Price sources

| | Primary: spot-hinta.fi | Fallback: porssisahko.net |
|---|---|---|
| Request | `GET https://api.spot-hinta.fi/JustNow` | `GET https://api.porssisahko.net/v2/latest-prices.json` |
| Returns | The current price | A list of 15-minute prices |
| Field | `PriceWithTax` | `price`, `startDate`, `endDate` (UTC) |
| Unit | EUR/kWh, so multiply by 100 | c/kWh |
| VAT | Included (25.5 %) | Included |
| Response size | Under 200 bytes | About 18 kB, 192 entries |
| Needs a correct clock | No | Yes |

Checked against live responses on 25 December 2026, saved in `tests/fixtures/`.
Both gave the same price for the same quarter hour. `/JustNow` returns the
15-minute price for Finland without parameters. The porssisahko.net `endDate` is
the last millisecond of the quarter hour.

To pick the fallback entry, format the current UTC time the same way as the API
does and compare strings: `startDate <= now < endDate`. No date parsing is
needed.

### Main loop

1. Connect to Wi-Fi. Set the clock with `ntptime`, and retry later if it fails.
2. Fetch at start-up and just after each quarter hour. Without a set clock,
   fetch every 5 minutes.
3. Try the primary source, then the fallback. After a failure, retry at
   increasing intervals, at least 1 minute apart.
4. Refresh the display continuously between fetches. Blank it during a request,
   so that one digit does not stay lit.
5. Reconnect Wi-Fi if it drops.

A price outside -100 to 600 c/kWh, or one that is not a number, counts as a
failed request. An unexpected error shows `Err` and the loop carries on.
HTTPS certificates are not checked; revisit that before the price controls
anything.

A request blocks the loop, so each one needs a timeout. A hardware watchdog
restarts the board if the loop hangs. The RP2040 watchdog allows about 8 seconds
at most, so timeouts and the Wi-Fi wait must fit within that or feed it.

### Display

| Situation | Shows |
|---|---|
| 0 to 99.99 | `12.34` |
| -9.99 to below 0 | `-1.23` |
| Below -9.99, or 100 and above | One decimal: `-12.3`, `123.4` |
| Does not fit with one decimal | No decimals: `1000`, `-100` |
| Does not fit at all (10000 or -1000 and beyond) | `Err ` |
| Starting up | `----` |
| No valid price | `Err ` |

The decimal point is lit on the digit before it (segment bit `0x80`), not given
a digit of its own.

A price is valid only for its own quarter hour. After that, if no new one has
arrived, show `Err` rather than an old number. Without a set clock, a price
expires 15 minutes after it was fetched.

## Left to do

All of this needs the physical board:

- All four digits are steady and the decimal point is in the right place.
- The total matches a hand calculation and changes at the quarter hour.
- It recovers without help from a Wi-Fi outage, a blocked primary API and a power
  cut.
- Slow requests do not trigger the watchdog.

## Open items

No decisions are waiting. Still unknown:

- How negative prices are taxed. The responses checked had none.
- The usage limits of the two services. Their documentation was not read.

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
| Fetching | The price list once a day; Wi-Fi off in between |
| Price source | Two APIs: porssisahko.net as primary, spot-hinta.fi as fallback |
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
  schedule.py        when to fetch, which price is current
  store.py           price list on flash
  log.py             messages, kept in a small file on flash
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

| | Primary: porssisahko.net | Fallback: spot-hinta.fi |
|---|---|---|
| Request | `GET https://api.porssisahko.net/v2/latest-prices.json` | `GET https://api.spot-hinta.fi/TodayAndDayForward` |
| Start time | `startDate`, UTC | `DateTime`, Finnish time with offset |
| Price | `price`, c/kWh | `PriceWithTax`, EUR/kWh |
| VAT | Included | Included |
| Response size | About 18 kB, 192 entries | About 25 kB, 192 entries |

Checked against live responses on 25 December 2026, saved in `tests/fixtures/`.
Both cover up to the end of the next day, once its prices are published.

### Main loop

1. At start-up, connect to Wi-Fi, set the clock with `ntptime`, download the
   price list and switch Wi-Fi off.
2. Each quarter hour, show the entry that matches the clock. No network is needed.
3. Fetch again daily at 13:00 UTC (15:00 Finnish winter time, 16:00 summer),
   setting the clock at the same time. If tomorrow's prices are not there yet,
   try hourly.
4. If connecting or fetching fails, switch Wi-Fi off and retry after 1, 2, 4 and
   so on minutes, up to an hour. The stored list stays in use.

The list is also saved to `prices.json` on flash after each fetch and read at
start-up. After a power cut the board does not know the time, so it needs Wi-Fi
once before it can use the list. If the price APIs are down then, the stored
prices are used.

A request blocks the loop, so each one needs a timeout. A hardware watchdog
restarts the board if the loop hangs. The RP2040 watchdog allows about 8 seconds
at most, so requests must fit within that.

A price outside -100 to 600 c/kWh, or one that is not a number, is left out of
the list. An unexpected error shows `Err` and the loop carries on. HTTPS
certificates are not checked; revisit that before the price controls anything.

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

A price is shown only during its own quarter hour. If the list has no entry for
the current one, or the clock is not set, show `Err` rather than an old number.

## Left to do

All of this needs the physical board:

- All four digits are steady and the decimal point is in the right place.
- The total matches a hand calculation and changes at the quarter hour.
- It recovers without help from a Wi-Fi outage, a blocked primary API and a power
  cut.
- Wi-Fi goes off after a fetch and comes back the next day.
- Downloading and reading the price list fits within the watchdog's 8 seconds and
  the board's memory.

## Open items

No decisions are waiting. Still unknown:

- How negative prices are taxed. The responses checked had none.
- The usage limits of the two services. Their documentation was not read.

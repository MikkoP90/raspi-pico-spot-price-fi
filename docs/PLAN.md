# Project plan: spot price display on Pico W

Status: proposed, 25 December 2026. See the state of each milestone below.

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

## Where the code stands

From reading the code. None of it has been run on hardware for this plan.

| File | Role |
|---|---|
| `spot-app-public.py` | Main app: Wi-Fi, fetch, price calculation, display |
| `Pico-8SEG-LED.py` | Display demo that scrolls "HELLO" |
| `mp-code-samples` | Early drafts; not valid Python (indentation is lost) |

Problems to fix, most severe first:

1. **The app cannot run.** It imports `datetime` and calls `datetime.strptime`.
   The [micropython-lib `datetime`](https://github.com/micropython/micropython-lib/blob/master/python-stdlib/datetime/datetime.py)
   module has no `strptime`.
2. **The total is wrong.** porssisahko.net v1 appears to return c/kWh with VAT
   included. The code multiplies that by 1.24 again and adds fees in EUR/kWh.
   The margin listed in the README is left out.
3. **The price never updates.** It is fetched and calculated once at start-up.
4. **The clock is never set**, so picking the current entry by time is
   unreliable without a computer attached.
5. **Only one digit stays lit most of the time.** The display is multiplexed,
   but the main loop sleeps for a second between refresh bursts.
6. **Some values display badly or not at all.** The decimal point takes a whole
   digit, and a string shorter than 4 characters (such as `0.1`) shows nothing.
7. **It does not start on power-on**, as there is no `main.py`.
8. **Wi-Fi credentials are written into the source file**, so they are easy to
   commit by accident.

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

The README's tax value, 2.79372 c/kWh, is an older rate with 24 % VAT.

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

## Milestones

| # | Work | Done when |
|---|---|---|
| 1 | Check both APIs from a normal network and save one real response from each. Record units, VAT, fields, size and usage limits | The price source table above is confirmed or corrected, including how negative prices are taxed |
| 2 | `tariff.py`, number formatting and response parsing, with tests | Tests pass for normal, negative, zero and 100+ values, using the saved responses |
| 3 | `display.py` | On the board, all four digits are steady and the decimal point is correct |
| 4 | `config.py`, `wifi_access.py`, `prices.py`, `main.py` | The board shows a total that matches a hand calculation and changes at the quarter hour |
| 5 | Failure handling and watchdog | It recovers without help from a Wi-Fi outage, a blocked primary API and a power cut |
| 6 | Update the README with setup steps; remove `mp-code-samples` and the two old scripts | A new user can get from a blank Pico W to a working display with the README alone |

Milestones 3 to 5 need the physical board.

### State

| # | State |
|---|---|
| 1 | Done, except negative prices and usage limits (see open items) |
| 2 | Done |
| 3 | Code written, not run on a board |
| 4 | Code written, main loop tested with a simulated board |
| 5 | Retries, price expiry, reconnect and watchdog written; not tried on a board |
| 6 | README has setup steps. The old scripts stay until the new code works on a board |

## Open items

No decisions are waiting. Still unknown:

- How negative prices are taxed. The responses checked had none.
- The usage limits of the two services. Their documentation was not read.

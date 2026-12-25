# The display: Waveshare Pico-8SEG-LED

A summary of what the code depends on, checked against Waveshare's schematic and
wiki on 25 December 2026. The full documents are linked at the end.

## Facts

| Item | Value |
|---|---|
| Display | FJ4401AH: 4 digits, 0.4 inch, red, common cathode, decimal points |
| Drivers | Two chained 74HC595 shift registers |
| Power | From VSYS; the wiki states 5 V, 30 mA |
| Board size | 52 x 21 mm |

## Wiring

| Signal | Pico pin | Use |
|---|---|---|
| DIN | GP11 (SPI1 TX) | Serial data |
| CLK | GP10 (SPI1 SCK) | Shift clock |
| RCLK | GP9 | A rising edge copies the registers to the outputs |

GP9 reaches RCLK through a 0 ohm link (R9). The schematic also shows an
unfitted link from GP3 (R10).

```
GP11 --> [595 U2: segments] --QH'--> [595 U3: digit select]
              | QA..QH                     | QA..QD
          510 ohm each                     |
              |                            |
           a b c d e f g dp          digits 1 2 3 4 (left to right)
```

Both registers share CLK and RCLK. Their outputs are always enabled (`OE` to
ground) and never cleared by hardware (`SCLR` to power), so **they can hold
anything at power-on**. The driver clears them when it starts.

## Driving it

Send two bytes, then raise RCLK. Bits go out most significant first.

1. **Digit select.** A 0 bit switches a digit on: `0xFE` first (leftmost),
   `0xFD`, `0xFB`, `0xF7` fourth, `0xFF` none.
2. **Segments.** A 1 bit lights a segment:

```
 bit:  7    6  5  4  3  2  1  0         aaa
       dp   g  f  e  d  c  b  a        f   b
                                       f   b
                                        ggg
                                       e   c
                                       e   c
                                        ddd   dp
```

Only one digit can be driven at a time, so the four are lit in turn, fast enough
to look steady. `src/display.py` gives each 2 ms. Segment codes are in
`src/formatting.py`.

## Unresolved: is there a clock on the board?

The wiki's feature list says the module has an onboard **DS3231 real-time clock
with a backup battery holder**. The schematic linked from the same page shows no
clock, battery or I2C wiring, and the demo code does not use one. Look for a
battery holder on your board. The code assumes there is no clock.

## Full documentation

- [Waveshare wiki page](https://www.waveshare.com/wiki/Pico-8SEG-LED)
- [Schematic (PDF)](https://files.waveshare.com/upload/e/e2/Pico_8SEG_LED_SchDoc.pdf)
- [74HC595 datasheet (PDF)](https://files.waveshare.com/upload/1/15/74HC595D.pdf)
- [Demo code, C and MicroPython (7z)](https://files.waveshare.com/upload/9/94/Pico-8SEG-LED-Code.7z)

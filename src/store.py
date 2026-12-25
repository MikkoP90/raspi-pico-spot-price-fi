"""Keep the price list on flash, so that it survives a power cut."""

import json
import os

import log
from prices import MAX_PRICE, MIN_PRICE


class Store:
    def __init__(self, path="prices.json"):
        self.path = path

    def load(self):
        """Return the stored price list, or an empty one if there is none."""
        try:
            with open(self.path) as file:
                return {
                    int(start): float(price)
                    for start, price in json.load(file)
                    if MIN_PRICE <= price <= MAX_PRICE
                }
        except Exception as error:  # missing or damaged file
            log.write(f"no stored prices: {error}")
            return {}

    def save(self, prices):
        """Replace the file in one step, so a power cut cannot leave half of it."""
        temporary = self.path + ".tmp"
        try:
            with open(temporary, "w") as file:
                json.dump(list(prices.items()), file)
            os.rename(temporary, self.path)
        except OSError as error:
            log.write(f"could not store prices: {error}")

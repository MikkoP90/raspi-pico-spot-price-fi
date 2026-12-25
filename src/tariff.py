"""Price calculation. No hardware imports, so it runs on a computer too."""


def total_price(spot, margin, transfer_fee, electricity_tax):
    """Return the total price of one kWh.

    All values are in c/kWh with VAT included. The spot price may be negative.
    """
    return spot + margin + transfer_fee + electricity_tax

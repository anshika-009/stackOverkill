# Checkout rules

These rules are the source of truth. If the code disagrees with a rule, the code is wrong.
If code looks odd but follows the rules, it is right.

## Amounts
- All amounts are whole cents.
- The catalog feed writes prices like `12`, `12.5`, `12.50`, `1,299.05` or `-4.50` (a credit).
  Surrounding spaces are allowed. Anything else, including more than two decimal places,
  raises `ValueError`.
- "Rounded" means to the nearest cent, with halves going away from zero.

## Discounts, in this order
Gift cards are the products whose SKU starts with `GIFT-`.

1. **Bulk:** when a product has 10 or more units in total, across all of its cart lines, it
   gets 5% off that total, rounded once. The discount is shared across that product's lines
   in the same way as a coupon (rule 3). Gift cards get none.
2. **Coupon:** applies to goods only (not gift cards), after bulk discounts. A minimum spend is
   met when that amount is equal to or above the minimum. A fixed coupon never exceeds it.
3. The coupon discount is shared across goods lines in proportion to their amounts. Shares are
   whole cents and add up exactly to the discount. Round every share down, then give the spare
   cents one each to the lines that lost the largest fraction. On a tie, the earlier line wins.

## Tax
- Each tax class is taxed on the total of its discounted lines, and rounded once per class.

## Shipping and points
- Shipping is 5.99. It is free when discounted goods come to over 50.00.
- An order with only gift cards has no shipping.
- Customers earn 1 point per whole 1.00 of discounted goods. Part amounts earn nothing.

## Quotes
- Different shops (each with its own catalog) are completely independent.
- A quote always reflects the current catalog prices, cart and coupon.
- Asking again for an unchanged quote must not look products up again.
- Each returned quote belongs to the caller. Changing it must not affect any later quote.

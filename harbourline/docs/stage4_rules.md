# Returns rules

`ReturnsService(gateway, stock_desk, journal)`:
- `record_sale(order_id, payment_id, quote)` stores a finished sale.
- `await request_return(return_id, order_id, sku, quantity)` refunds and restocks, and returns
  `{"return_id", "order_id", "refund_cents"}`.

`provider.py` shows how the outside systems behave. Do not edit it.

## What was paid
- Refunds are based on the sale exactly as it was when recorded. Later price changes, or
  changes the caller makes to its quote object, have no effect.
- A product's **paid amount** is the total of its discounted lines plus its share of tax. The
  tax charged on each tax class is shared across the returnable products of that class, in
  proportion to their discounted amounts, in the same way as a coupon (stage 1, rule 3).
  Products are ordered by their first line in the cart.
- After `k` of the `q` units of a product have been claimed, the total refund for that product
  is `paid × k / q`, rounded. Each return gets the difference from the previous total.
- Shipping is refunded once, as part of the return that claims the last unclaimed unit of all
  the goods in the order. Gift cards cannot be returned and do not count.
- A refund of zero makes no provider call. The goods are still restocked.

## Claims
- A valid request **claims** its units at once, before any money moves. Its refund amount is
  fixed at that moment.
- Claimed units stay claimed, whether or not the refund has been confirmed. No units can be
  claimed twice.
- An unknown order, a gift card, a product not bought, or a quantity that is not positive or
  exceeds the unclaimed units raises `ReturnError` and claims nothing.

## Return IDs and retries
- A return ID stands for one refund. Using it with a different order, product or quantity
  raises `ReturnError`.
- Repeating a return ID, at the same time or later, never refunds or restocks again.
- Try the refund at most 3 times per request. If the last try times out, ask the provider
  whether it was made. If it was not, raise `RefundPending`.
- Sending the same return again resumes it. **Unlike a new order submission, it is the same
  refund**: same idempotency key and same amount.
- Restock only after the refund is confirmed, and exactly once, even if an earlier attempt
  failed partway.

## Restarts and cancellation
- The process may stop at any moment. A new service given the same journal, gateway and stock
  desk must follow every rule above, including for returns that were in progress. Anything
  needed for this must be in the journal **before** the action it protects. Only append to it.
- A caller may be cancelled at any moment and must see the cancellation. Once a refund request
  has been sent, the return carries on to its normal end. Other callers are not affected.

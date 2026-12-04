# Dispatch rules

`DispatchService.place_order(order_id, cart, coupon)` quotes, holds stock, takes payment and
removes the stock. Many orders run at the same time. `gateway.py` and `warehouse.py` show how
the outside systems behave. Do not edit them: grading uses its own copies.

A **submission** starts when `place_order` is called for an order ID that is neither running
nor completed. It ends in success or failure. Calls that arrive while it runs **join** it.

## Results
- Success returns `{"order_id", "payment_id", "charged_cents"}`.
- Failure reaches the caller as an exception: `OutOfStock`, `PaymentDeclined`, or
  `GatewayTimeout` when the payment could not be taken.

## Money
- The amount charged is the quote total for that cart and coupon.
- A customer is charged at most once per submission, even when replies are lost.
- Try payment at most 3 times in total. A timeout may be retried. A decline is final.
- All tries for one submission use one idempotency key. The provider remembers the result of
  each key, including declines. A new submission after a failed one is a fresh payment.
- If the last try times out, ask the provider whether the payment was taken. If it was, the
  order succeeds.

## Stock
- Never hold or sell more than is available.
- The same product may appear on several cart lines.
- A failed submission leaves nothing held.

## Concurrency
- Orders with no product in common must not wait for each other.
- Orders with products in common must always finish, whatever order their carts list them.

## Repeats
- Calls with the same order ID that join a submission, or come after it succeeds, must not
  charge again or take stock again. Each gets the same receipt details.
- Using an order ID that is running or completed with a different coupon, or different total
  quantities per product, raises `OrderConflict`. It must not disturb the original.
- After a failed submission, the same order ID may be submitted again.
- A receipt belongs to the caller. Changing it must not affect later receipts.

## Cancellation
A caller may be cancelled at any moment. It must always see the cancellation.
- Cancelling one caller never disturbs other callers waiting on the same submission.
- If **every** caller is cancelled **before the first payment request is sent**, the
  submission is abandoned: nothing is charged and nothing stays held.
- Once the first payment request has been sent, the submission runs to its normal end, even
  if every caller has gone. If the payment succeeds, the stock is removed and the receipt is
  kept for later calls.

# Inventory rules

## Event feed
- Each event has a `source`, an `event_id`, a per-source counter `seq`, a time `at`
  (ISO 8601 with a UTC offset), a `kind`, a `sku` and a `qty`.
- Apply events in the order they really happened. If two happened at the same instant, order
  by source name, then by `seq`.
- Sources sometimes deliver an event twice. A redelivery must count once. Each source numbers
  its own events, so an `event_id` is only unique within its source.

## Kinds
- `receive` adds stock. `ship` removes it.
- `adjust` adds a signed correction. It may leave stock on hand below zero until the next
  count. Keep that figure as it is.
- `stocktake` is a physical count and replaces the figure on hand.
- `void` cancels the event from the **same source** whose `event_id` equals the void's `ref`.
  A cancelled event counts as if it never happened, whatever its kind, and wherever the
  void falls in time or delivery order. Neither a void nor a cancelled event appears in
  `history`. Voids are never themselves cancelled.

## Holds
- Available stock is on hand minus active holds, and is never reported below zero.
- A hold is all or nothing: either every line is held or nothing changes.
- A cart may list the same product on more than one line.
- A hold that asks for too much raises `OutOfStock`. Every quantity must be positive;
  otherwise the hold raises `ValueError`.
- The clock returns an aware datetime. Its UTC offset can change while the system runs
  (for example when summer time starts). All time limits are real elapsed time.
- A hold lasts 15 minutes. At exactly 15 minutes it has expired, and its stock is free again
  immediately. Committing an expired or unknown hold
  raises `ReservationError`.
- Reserving again with the same order and the same total quantities changes nothing, including
  the expiry time. Reserving the same order with different quantities
  raises `ReservationError`.
- Releasing is safe to repeat. Committing removes the held stock from stock on hand.

## Reports
- A snapshot is a copy. Changing it must not change the live figures, and the book must not
  change the data it was created from.

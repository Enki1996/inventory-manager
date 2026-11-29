# IMS TB 1.15

Database schema remains V12. No migration or new numbering counters required.

## Notifications
- Fresh authenticated database snapshot on open and manual refresh; not limited to the most recent 500 movements or five alerts per section.
- Missing materials: physical zero stock, including automatically inactive catalog entries and inactive lots; independent item IDs, book and SKU. Manually disabled item entries remain excluded by the existing statements rules.
- Near expiry: same default cutoff as warehouse statements (through end of the current month next year, excludes already expired lots).
- Scarce: default threshold below 20% of monthly requirement, usable stock only.
- Dormant: active item with physical stock, registered at least two calendar months ago, no non-reversed outgoing movement in the last two calendar months (Baghdad time). A newly registered item is not yet dormant.
- Pending paperwork: all pending movement records.
- Shared authenticated read access follows existing movement and statement policy.

## Vouchers
- Main receipt/dispatch/department-return submission asks whether to print. Movement history expanded details and item/department shipment history also offer reprint.
- Printable A4 landscape document, Arabic and English, permanent existing movement code (IN/OUT/RET plus unique numeric ID), paper references, lines, prices, book, source/destination, recorded employee and signatures. Browser print/Save PDF.
- Reprint is read-only and shows reversals and paperwork status as currently recorded. Item/book labels come from current catalog; not a new immutable document snapshot. Opening balances and corrections are not shipment vouchers.

## Verification
Targeted test_tb115.py and TB 1.1 regression (release assertion adjusted for test run) passed. Browser rendering and physical print not verified.

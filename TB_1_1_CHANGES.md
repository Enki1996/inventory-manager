# TB 1.1 — Beta feedback update

SQLite schema 12 (additive). Back up the database before deploying; retain the existing Railway volume. No replacement database is bundled.

- Items with physical balance zero are automatically inactive. Receipt/return/positive stock changes reactivate only automatically inactive items. Existing manually inactive items are preserved. Items with opening balance reactivate on initial stock. Manual inactive items can be received/returned only when explicitly selected with the inactive checkbox and remain inactive; dispatch is prohibited.
- Lot status is separately editable by users with item-write permission in the relevant branch, audited without modifying physical quantity. Disabled lots cannot be dispatched or recommended by FEFO; they remain in physical stock/history.
- Opening lots now store their own manufacturer. Existing lots inherit their catalog manufacturer as a migration default, which may not reflect an independently documented historical lot manufacturer.
- Separate item IDs/SKUs permit the same names in multiple books. Shipment lines require a book before product in the UI, with text search at the top of the item popup; server rejects mismatched books/branches when supplied. Legacy API clients may still identify an item/lot directly by ID.
- Internal returns accept new or previously recorded lots, including expired dates, and do not require a recorded prior issue or original order number. Return voucher number and department remain required.
- Reports/overview mobile containment and scrollable tables. Historical reporting and missing/scarce statements retain their ability to report zero-stock records. Inactive product selection in reports is opt-in.
- Valid existing session redirects login page to dashboard; homepage links route back to dashboard if authenticated. Existing expiry and sign-out controls remain.
- TB 1.1 version label. Targeted backend tests in `test_tb11.py`. Older tests contain historical release assertions.

Local Chromium navigation was blocked by the environment, so live browser appearance must be verified after deployment.

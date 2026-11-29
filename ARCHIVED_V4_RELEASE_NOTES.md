# Archived file: V4_12_CHANGES.md

# V4.12 — Annual requirements and flexible warehouse statements

## Item catalog

Field: **كمية الاحتياج السنوي** / Annual requirement quantity

- New nullable SQLite `items.annual_need` INTEGER, non-negative; annual quantity is expressed in the product's own registered stock unit.
- Field is included in Add/Edit Item and shown in the inventory table. Existing items have `NULL` (not entered); blank new entries also remain `NULL`.
- Edits preserve this field when omitted by an older client, or save an explicit blank as `NULL`.
- Create/update and backups include this value. Older database contents, batches, lot prices, and ledger movements remain intact.

## Near-expiry report

- Default: same calendar window as V4.11 — from the current Baghdad date to the **first day of the same month next year**, *exclusive*. For Nov 2026, the cutoff is **2027-12-01**; Nov 30, 2027 is included.
- Users can pick a different cutoff date using the date picker in **المواقف → موقف المواد قريبة النفاذ**. The *cutoff itself is not included*.
- A reset button returns to the original default.
- Already-expired lots are excluded and separately counted. Batches stay independent by expiry and price.

## Scarce and surplus positions

- The user enters a percentage on each report; no official percentage is hardcoded.
- Eligible products must have positive `annual_need`.
- Counted stock is the sum of lots with **known expiry on or after today**, to avoid treating expired or unverified stock as usable. Both unknown-expiry and expired lots are excluded from percentage calculations; physical quantities remain in the database unchanged.
- `percent = usable_remaining / annual_need * 100`.
- Scarce condition: `percent < scarce_threshold` (strictly below).
- Surplus condition: `percent > surplus_threshold` (strictly above).
- Example: yearly need 1,000 and usable stock 200 => 20%. Enter 25% for scarcity and it appears. Yearly need 1,000 and usable stock 1,500 => 150%. Enter 125% for surplus and it appears.
- The missing-materials report is unchanged: active items whose **total physically recorded** stock is zero, including items without receipts.
- All four statements remain authenticated and read-only. This update does not affect stock quantities or movement history.

## API

`GET /api/positions?expiry_before=2027-12-01&scarce_pct=25&surplus_pct=125`

All three query parameters are optional. `expiry_before` is a valid ISO date and is exclusive. Percentages must be >0 and <=1000 with up to two fractional decimal places. Without a percentage, its report returns no classification rather than assuming an official rule.

## Schema and compatibility

- `APP_RELEASE = 4.12.0`; SQLite `SCHEMA_VERSION = 8`.
- Additive migration checks for `items.annual_need`, adding it if missing, with no replacement of database files.
- V4.11 database migration and V4.11 backup import were tested; older data remains intact.
- No new hosting architecture. Keep the existing Railway `/data` volume and private repository.


# Archived file: V4_13_CHANGES.md

# V4.13 — Detailed inventory & statements

- Inventory and Batches & Expiry are combined in one Inventory tab; old `#batches` URLs redirect to Inventory.
- Inventory defaults to **available, unexpired dated** stock. Other options: zero stock, items with expired stock, stock lacking an expiry date, and all records. Inactive products can be displayed optionally.
- Product tables support search (including batches/aliases), branch and book filters, sorting, and show/hide columns (settings stored only in the local browser).
- Expand a product to inspect all catalog fields and **every current stock lot**, including zero-stock/expired lots, batch numbers, expiry dates, and individual lot prices.
- Read full recorded movements via the **authenticated, read-only, paginated** `/api/items/{item_id}/history?limit=50&offset=0` endpoint. Unlike the dashboard's last-500 movements list, it can retrieve the full saved movement-line history in pages.
- All four مواقف reports now display detailed grouped item rows with column toggles; near-expiry report groups matching lots under their product and allows expanding to inspect its other lots.
- No database migration: SQLite schema remains V8, and historical records and existing accounts are unchanged.
- Column hiding is only a presentation control and does not restrict the user's authorization to see those fields.
- This release is a code-only update. Deploy on the same Railway service, retaining the /data persistent volume. Back up the database first.
- Verify `/api/health` reports release `4.13.0`, schema `8`.


# Archived file: V4_14_CHANGES.md

# V4.14 – Interface fixes (no database migration)

- Replaced the broken inline Show / hide columns dropdown with a responsive, searchable, accessible centered dialog, selection controls and Apply/Cancel. Settings remain per browser; the item-name column stays visible.
- Explicit Show lots / Hide lots buttons next to each product's stored lot count. Expand rows to see ALL batches first (lot ID, batch number, expiry, remaining quantity, unit price, status), then all catalog fields and complete paginated movement history. Includes zero-balance and expired lots. This is a read-only presentation change.
- History badges renamed **Warehouse intake / إدخال مخزني** (light green) and **Warehouse dispatch / إخراج مخزني** (light red). Returns and adjustments retain distinct meanings and colors.
- Removed the note below the Incoming Shipment form that explained internal returns. No other warning or FEFO safeguards have changed.
- Arabic remains the default, with English switch; labels are editable under static/locales/ar.json.
- SQLite **schema remains V8**; release `/api/health` is **4.14.0**. No database files in the ZIP.

## Safe upgrade

1. Download a complete database backup first.
2. Replace SOURCE files only in the existing private GitHub repository (do not upload a database file).
3. Redeploy the same Railway service with the existing `/data` volume attached.
4. Verify `/api/health` shows `release: 4.14.0` and `version: 8`.
5. Hard refresh the browser (Ctrl+Shift+R) if it still displays old assets.

Do not restore this ZIP through the app's Backup & Restore screen: it is source code, not a database snapshot.


# Archived file: V4_15_CHANGES.md

# Hospital Warehouse IMS V4.15 — Monthly need statements

## Calculation rules (موقف المواد الشحيحة / موقف المواد الفائضة)

The registered **كمية الاحتياج السنوي** stays on each item, unchanged.
For each eligible item:

- `monthly_need = annual_need / 12`
- `stock_percent_of_monthly_need = (usable_warehouse_stock / monthly_need) × 100`
- **موقف المواد الشحيحة:** usable stock **strictly below 20%** of monthly need by default (`scarce_pct=20`).
- **موقف المواد الفائضة:** usable stock **strictly above 120%** of monthly need by default (`surplus_pct=120`).
- Both thresholds can be changed independently in the report, and reset to the defaults with **استعادة النسبة الافتراضية**. User-custom values are per current browser session/report interaction, not permanent company-wide policy.
- Exactly 20% does *not* count as scarce; exactly 120% does *not* count as surplus.
- This release interprets the requested 120% threshold as **120% of monthly need (1.2×)**, not 120% *above* monthly need (2.2×).

### Example
Annual need = 1,200 vials; monthly need = 100 vials.

| Usable stock | % of monthly need | Result at defaults |
|---:|---:|---|
| 19 | 19% | Scarce |
| 20 | 20% | Neither (boundary) |
| 100 | 100% | Neither |
| 120 | 120% | Neither (boundary) |
| 121 | 121% | Surplus |

**Usable stock** means remaining units from dated, unexpired lots. Expired lots and lots without an expiry date are not counted in these two statements. They remain visible elsewhere in Inventory. An item without a positive annual need is excluded from scarce/surplus and included in the "requirement not entered" count. Zero usable stock **is** scarce if the annual need is positive; missing (zero physical stock) is separately available under موقف المواد المفقودة.

## Interface

- Scarce and surplus cards show their matching counts and active percentages.
- The report input uses **النسبة من الاحتياج الشهري (%)**, defaults to 20 / 120, and permits a temporary custom percentage (positive, max 1000, two decimal places) with a reset button.
- Tables now offer the **الاحتياج الشهري** and **نسبة الاحتياج الشهري** columns in the Show/Hide Columns dialog, in addition to the existing annual requirement. Expand item rows to view per-lot expiry, amounts, and prices.
- All other المواقف and all existing inventory, shipment and FEFO operations are unchanged.

## Database / deployment

- **SQLite schema remains 8.** There is no migration, database replacement, or stock modification in this release. Monthly need is *derived* from stored annual need (not stored as another editable field).
- `/api/health` reports `release: 4.15.0`, `version: 8`.
- To deploy: backup your current live data, update your existing private GitHub repository with extracted source files, redeploy the same Railway service, and keep `/data` connected. Do **not** upload a demo restore backup for a code update.

## Validation

Tests include default 20/120 thresholds, custom overrides, strict boundary values, fractional monthly requirements, missing annual needs, expired-but-physically-present lots, existing inventory/FEFO/shipments, and restore compatibility. The browser environment blocked local navigation, so visual inspection on the live Railway app remains necessary.


# Archived file: V4_16_CHANGES.md

# V4.16 — رصيد افتتاحي (Opening Stock)

## Add new item — two paths

1. **Default: no opening balance.** The Add Item form displays the usual branch, names, unit, approved book, manufacture date, manufacturer, annual need, and alternative names. It hides batch/lot number, expiration date, unit price and quantity. The database creates the catalog record with a zero stock balance **and no new stock lot or movement**. Those values can be recorded later via an incoming shipment.
2. **Tick رصيد افتتاحي.** The checkbox reveals five required fields: opening quantity, batch number, expiration date, price in dinars, and price in fils. The backend validates positive integer quantity, the branch/book/unit rules, a supplied lot/expiry, and 0–999 fils. It atomically creates an item, a priced stock lot with the opening balance, an `OPEN-######` movement record, and an audit record. This does *not* require a fictitious incoming receipt. It remains visible in stock history and downloadable database backups.

## Accounting and history

The existing schema V8 does not support an additional movement-kind enum without a table rebuild. To protect production data, an opening balance is stored as an `ADJUST_PLUS` movement with an unambiguous `route='opening_balance'`, reference `OPENING-BALANCE`, a unique code `OPEN-######`, and action `OPENING_BALANCE_CREATED` in the audit log. The interface displays it as **رصيد افتتاحي / Opening balance**, not a supplier receipt. It is added exactly once in the item-creation transaction.

Editing product reference information never overwrites a historical lot or its movement price. New received batches continue using the existing receiving workflow, including their own expiry dates and prices. A new product registered as part of an outgoing shipment can immediately be selected if its opening balance has been created; otherwise it still requires a documented receipt.

## Deployment

- **Schema:** V8 (unchanged)
- **App release:** `4.16.0` at `/api/health`
- **Upgrade:** push the extracted files to the same private GitHub repository, redeploy the existing Railway service, retain its existing `/data` volume, and never upload a demo `.sqlite3` file with code.
- **Safety:** export a backup before deploying; do not restore a backup for this UI/API update. Confirm accounts, balances, and movements after redeployment.
- **Verification:** open **المخزون → صنف جديد**; the opening stock fields must remain hidden until the checkbox is selected. Add one catalog-only item and one opening-balance item; confirm the former has zero stock and the latter has a uniquely recorded `OPEN-` movement.

## Tests

```
python test_v416_opening.py
python test_v415_monthly.py
python test_v414_release.py
python test_v413_details.py
python test_v412_regression.py
python test_v412_fefo.py
python test_v412.py
```

These tests create isolated temporary local databases. A separate isolated browser/component check verified the checked/unchecked form layout at desktop and mobile sizes, but a live Railway browser walkthrough has not been performed.


# Archived file: V4_17_CHANGES.md

# Hospital Warehouse IMS — V4.17

## What changed

### 1. رصيد افتتاحي — multi-lot opening balance
- Add Item defaults to **no opening balance**: no initial quantity, price, batch number, expiry date or manufacture date fields appear.
- Tick **رصيد افتتاحي** to reveal one opening-lot row.
- Click **+ Add another batch** to enter up to 40 separate opening lots in the same new-item registration.
- Each lot records `batch_no`, `manufacture_date` (optional), `expiry_date` (required), `opening_qty` (positive integer), `price_dinars` and `price_fils_component` (both required, can be zero).
- All lots are created **atomically**, along with one `رصيد افتتاحي` movement that has a separate line for each lot and an audit record. Invalid input rolls back the entire transaction.
- Expiry dates and manufacture dates belong to each individual lot. A catalog-level reference date does **not** overwrite multiple actual lot dates.
- Legacy single-opening fields sent by older clients remain accepted.

### 2. حركة المواد
- New dedicated sidebar tab **حركة المواد** lists registered items and supports searching by name, batch, SKU and alternate names.
- Click **Track movements** to see a read-only popup with **all recorded shipment documents involving that item** (not just the latest 500 global movements).
- Each document displays its date, movement ID, direction, route, paperwork references, source/recipient, operator, pharmacist/authorization when applicable, and **every line on the shipment** with lot, expiry, manufacture date, quantity and saved movement price.
- Loading is paginated to avoid a huge response on active warehouses. No stock quantities are changed by opening a history popup.

### 3. الملف الشخصي
- New self-service My account page accessible in the sidebar and account menu.
- Staff may edit **full name, phone, email, age and job title**. All are optional except full name.
- Role, username, assigned warehouse branch, password, account activation and sessions cannot be changed through this route.
- Only the logged-in staff member can read/update their own contact fields. Updates are audited without recording the actual contact information in the audit detail.

### 4. Departments
- Each department row shows the **last recorded department shipment date**, its total shipment count, and a **Shipment history** button.
- The button opens a read-only, paginated document timeline with all line details and document references.
- Movement badges retain the requested colors: **إدخال مخزني = light red** and **إخراج مخزني = light blue**; opening balances have a separate amber badge.
- Creating, renaming and deactivating departments still work as before.

## Database migration / deployment

**App release:** 4.17.0  
**Schema version:** 9

V4.17 adds nullable `batches.manufacture_date` and optional profile columns on `users`, plus performance indexes for the read-only shipment timelines. It does not delete or replace existing items, stock lots, movement records, accounts, branches, books or requisition references.

Upgrade is automatic on startup using the existing `/data/warehouse.sqlite3` attached to your **same** Railway service. A database backup from schema V8 can also be restored and migrated to V9. Restoring a demo/test database is unnecessary and would overwrite your live records.

**Before deployment:** export a full backup of the existing database and keep a copy off Railway. Do not upload the database file to GitHub. Update the application source files, keep the existing `/data` volume attached, and redeploy. Check `/api/health` for `"release":"4.17.0"` and `"version":9`.

**Testing:** V4.12–V4.16 regression tests, V4.17 backend integration tests, in-place V8 → V9 upgrade, and restore of an original V4.16 backup passed. JavaScript syntax passed. A full browser UI test was not possible because local browser navigation was blocked; verify screens on Railway with fictional data before operational use.

This remains a shared warehouse test build. Personal employee information must be handled as private data, and real hospital use requires production security review, encryption/off-site backups and tested restore procedures.


# Archived file: V4_18_CHANGES.md

# V4.18 Changes

- Account menu redesigned with matching profile and logout actions, removed Return Home.
- Password change moved to My Account; audit tab admin-only.
- Administrators can view employee-entered profile information, with no password hashes exposed.
- Notification button opens summary dialog for expired/expiring lots, no-stock items and missing emergency paperwork.
- Outgoing stock selection is expiry-first. The exact batch ID remains the transaction reference and is shown after selection; when multiple lots share a date an additional explicit selector appears. Quantity warnings appear before submission and server-side stock validation remains.
- Schema remains V9; no database reset or restore is required.
- Restore unchanged; apply by replacing code in the existing GitHub repository and redeploying the same Railway service with its current `/data` volume.


# Archived file: V4_19_CHANGES.md

# V4.19 — Numbered lists and two-stage item details

Updated from V4.18 without changing the SQLite database schema (V9).

1. Inventory and warehouse statements show a sequential `#` column starting at 1, recalculated after filters and sorting. The **حركة المواد** item list also numbers its visible rows starting at 1. Within each movement record **and** item/department shipment history popup, product lines are numbered for easier reading. The all-lots subtable was already numbered and remains so.
2. The row chevron appears when the item has more than one stored lot. Clicking it displays the lots table **only**, with each lot's batch, manufacturing date, expiry, quantity, price, and status.
3. A second chevron labeled **Full item information & movement history** reveals the reference details and paginated history; it starts closed every time the main row is opened. Clicking the first chevron again closes everything.
4. Removed the redundant **View lots / Hide lots** button in the lot-count column. For items with one or zero stored lots, users may click the item name to inspect its details without an unnecessary first-level chevron.
5. This is a presentation-only update. No database migration, no quantity changes, and no new tables.

**Deployment:** Back up the database from the admin dashboard, replace the source code in the same private GitHub repository, and redeploy the existing Railway service with the `/data` volume still attached. Check `/api/health` returns `release: 4.19.0` and `version: 9`. Hard-refresh the browser if cached assets persist.

**Validation:** Ran the existing 10 test scripts individually (they use isolated databases) and a JavaScript DOM-output structure check. Local Chromium could not access the test server or inject the isolated preview's CSS due to its administrator restrictions; manual visual verification on the live test site remains necessary.


# Archived file: V4_20_CHANGES.md

# V4.20 — FEFO recommended star and expandable movement documents

- Restores a prominent ★ marker on the *earliest usable expiry date* within the outgoing shipment expiry dropdown. Keeps the exact stored lot ID for the issued stock; equal-expiry lots remain disambiguated by the existing secondary batch selector. FEFO validation and shortage alerts remain unchanged.
- Adds an accessible expansion button (with a line count) beside each movement in the recent activity, movements register, and pending-paperwork list. Default view shows one line plus count, and expanding shows **all receipt/issue lines** with numbered positions, item, batch, manufacturing date, expiry, quantity, unit price, plus movement document metadata.
- This update is display-only: no database schema migration or existing-stock reset. V9 remains in use.
- After deploying to the existing GitHub/Railway service, verify `/api/health` reports `release: 4.20.0`, and check the new controls on your live data.


# Archived file: V4_21_CHANGES.md

# V4.21 Changes — Encrypted Google Drive auto backup

1. Added admin-only OAuth web flow requesting Google Drive `drive.file` permission.
2. Added server-side refresh token persistence encrypted on the existing Railway `/data` volume. Google Drive access credentials are never returned to the browser.
3. Added encrypted AES-256-GCM upload of SQLite online snapshots, preserving the V9 ZIP restore format and SHA-256 manifest inside the encrypted envelope.
4. Added a manual **Back up now** action and an authenticated **Download restorable ZIP** cloud backup action.
5. Added a protected scheduled endpoint and separate Railway Cron entry script, two slots daily (10:00 and 14:00 Asia/Baghdad). Each slot is idempotent. These scheduled backups only run once Cron is deployed and configured.
6. Added admin backup status including last success, failure and recent uploaded files, plus success/failure audit events.
7. No database schema change, no changes to existing inventory movement logic, and no data reset.
8. Current scope intentionally excludes destructive cloud retention/pruning and automated restore.


# Archived file: V4_22_CHANGES.md

# IMS V4.22 — Release notes and deployment

## Access and recovery
- The installation owner (default existing username `enki`) is the only account permitted to access Google Drive APIs and controls, including OAuth, browsing, export, manual cloud backup and direct restore. Optional Railway variable `WAREHOUSE_ULTRA_ADMIN_USERNAME` must only be set to the actual existing owner account, and is not editable from the website. Other administrators cannot reset or modify the owner account. The existing cron secret remains the machine-only authorization for scheduled backups.
- Administrators retain local ZIP export and restore. Non-owner admins may restore only newly signed local exports. Older/unsigned ZIPs require the owner. The current owner's password and account identity are preserved during restores. The signing key is derived via domain-separated HMAC from the configured existing backup key, not a new secret. Protect exported ZIPs, which contain sensitive database contents including password hashes.
- Cloud direct restoration downloads and decrypts on the backend, asks for RESTORE and the current owner password, requires a valid CSRF token, validates ZIP and SQLite integrity, saves a local server-side safety snapshot before replacing records, records restoration in the restored database and signs out all users. Local and cloud recovery are destructive operations; test on isolated data. The 55 MB compressed / 220 MB uncompressed restore limits are unchanged.
- Keep the same encryption key, OAuth credentials, cron secret, service and persistent /data volume. No cron-worker update or schema migration is required.

## Interface
- Stock receipt/issue voucher terminology, shared stacked-label spacing, localized formerly mixed-language UI labels, fixed-unit display translations, removal of testing/demo wording from the live app chrome; the landing page still labels illustrative dashboard examples as previews. Data entries and official stored register names remain unchanged.
- The opening balance dialog retains a separate “Add another opening lot” label because this adds a lot of the same material, not a different product.

## Deploy
1. Create a manual encrypted Drive backup and download a secure local copy before updating.
2. Extract this archive and replace the main IMS GitHub source files only. Keep the existing Railway services and /data volume. Never upload secrets or database backups to GitHub.
3. Redeploy the existing main service and check `/api/health` for release 4.22.0 and database version 9.
4. Verify the actual owner username. Default `enki` should match the existing account; if not, configure the correct existing username via the Railway variable above.
5. Check owner and ordinary admin accounts, language switch, receipt/issue workflow, manual backup, and the next scheduled backup. Verify direct restoration against a separate test deployment, not active inventory.

## Validation and limitations
- Local mocked Google Drive API tests cover owner access, denial for ordinary admins, signed local restore, rejection of unsigned local restore by staff, encrypted upload/download, password confirmation, direct restore and session invalidation. Existing opening balance, staff/warehouse functionality and two-line receipt tests passed.
- Python and JavaScript syntax checks passed. Browser smoke test could not run because the environment blocked localhost browser navigation; complete visual and bilingual QA remains necessary. Real Google and Railway integration were not exercised. No independent security audit, durable rate limiting, full maintenance-mode write drain, off-volume immutable audit archive or retention policy is included. Schedule backups and restore testing independently of deployment.


# Archived file: V4_23_CHANGES.md

# IMS V4.23 — New Home, official logo, Privacy & Terms

- Rebuilt the public, one-page Home experience with working anchor navigation: Home, Features, Workflow, Data Protection. Responsive and Arabic-first.
- Featured the user-supplied official المذخر IMS logo. Optimized logo artwork for header, login, dashboard sidebar, footer and favicon.
- Added **separate bilingual** `privacy.html` and `terms.html` pages linked from the Home footer. The policy text is an administrative draft that must be reviewed/approved by the responsible hospital; no invented hospital contact details or legal guarantees.
- Homepage includes interactive sample Lots / Movements / Statements preview (illustrative only).
- No changes to the database schema, authentication, inventory, shipments, reports or cloud-backup logic. Existing database remains in `/data`.
- `GET /api/health` now shows release `4.23.0`, schema remains V9.

## Deployment
1. Export a manual backup first.
2. Replace code in the **existing private GitHub repository** and deploy the **same Railway service**.
3. Keep the existing `/data` volume and all secret Railway variables untouched.
4. Verify `/`, `/login.html`, `/privacy.html`, `/terms.html`, `/dashboard.html` (requires login) and `/api/health`.
5. Review legal text before treating it as a hospital-adopted policy.

The home page anchors and legal text can be edited in `static/index.html`, `static/privacy.html`, `static/terms.html`; Arabic terms in `static/locales/ar.json`, design in `static/marketing.css`.


# Archived file: V4_24_CHANGES.md

# IMS V4.24 — Interactive hero refresh

- Replaced the large logo in the hero with a lightweight, illustrative warehouse operations network (incoming → central warehouse → distribution and movement tracking).
- Added very slow animated architectural guidelines, subtle flowing connection paths and a soft scanner highlight. Pointer movement adds restrained lighting and a small perspective tilt. Respects prefers-reduced-motion and coarse-touch devices.
- Official supplied IMS logo remains in navigation, footer, login, dashboard and favicon, but is **not the oversized hero graphic**.
- Preserved the anchored single-page Home, sections, bilingual content, Privacy Policy, Terms of Use, authentication, database, FEFO, shipments, audit/backup logic.
- UI-only change. Database Schema V9 unchanged; existing Railway `/data` volume and environment variables must stay attached.
- Static assets cache-busted to 4.24.0. `GET /api/health` reports `release: 4.24.0`.

## Deploy
Export a backup, replace the existing private GitHub repository files with these extracted files, and redeploy the **same Railway service**. Do not upload or restore a database file. Verify Home on desktop/mobile with and without animation, language switch, anchor navigation, Login, legal routes and `/api/health`.

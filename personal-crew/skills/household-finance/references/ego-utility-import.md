# Read-only utility import through Ego Lite

This is a future, separately approved action. Creating the skill or installing the
agent does not authorize an account scan.

## Before the browser

1. Read the vendor-managed `ego-browser` skill and run its preflight.
2. State the exact provider, site, pages, date range and fields to read.
3. Explain whether the result will download data, read visible values or both.
4. Get Luis's exact yes for that read-only session.
5. Confirm the selected model is local; no account data goes to a cloud model.

## Browser boundary

- Use Ego Lite's existing signed-in profile. Never ask for or type a password.
- Hand off at login, CAPTCHA, 2FA or account recovery.
- Never open payment, purchase, tariff-change, cancellation or complaint-submit
  controls. View-only pages only.
- Do not read cookies, local storage, session tokens or network authorization
  headers.
- Do not screenshot unrelated account data.
- One TaskSpace named for the provider and purpose. Finish with `keep: []` unless
  Luis asks to retain the page.

## Preferred evidence

In this order:

1. CSV export of hourly, half-hourly or daily consumption.
2. PDF invoices and contract documents.
3. Visible invoice and consumption tables.
4. Screenshots only when no export exists; record the timestamp and page.

For each downloaded file:

- after Luis approves that exact downloaded file, record it with
  `finance.py attach --kind ... --provider-id ... --confirm-sensitive`;
- let the command store it under `data/finance/documents/` with mode 0600 and a
  SHA-256 receipt;
- never rename or edit the original source;
- map rows through `finance.py import-csv` or a reviewed JSON bundle.

## Pepe Energy minimum read

When Luis later approves it:

- current contract, power capacity and effective date;
- invoices for the period before and after the power increase;
- hourly/daily consumption curves;
- meter serial and readings;
- any distributor inspection or claim history;
- payment/instalment schedule but never card or bank credentials.

After the read, produce:

- import receipt;
- deterministic analysis artifact;
- a list of missing evidence;
- the separate dispute packet if requested.

Do not send anything to the provider as part of the browser read.

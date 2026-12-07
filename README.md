# Lucky Traders WhatsApp Bookkeeping Bot — starter

This is source code, not a live deployed bot. It needs deployment and Meta credentials.

## Commands
- `HELP`
- `RATE 103.20`
- `FUND 650000 [note]` — INR payable
- `USDT 6298.45 [note]` — USDT quantity
- `PAID 100000 [note]` — INR paid
- `CHECK` / `REPORT`

The bot silently ignores all senders except `ADMIN_PHONE` (default 917330740324), stores records in SQLite, and ignores duplicate WhatsApp message IDs.

## Render environment variables
`ADMIN_PHONE=917330740324`
`DB_PATH=/var/data/lucky_traders.db`
`VERIFY_TOKEN=<new long random secret>`
`WHATSAPP_TOKEN=<Meta access token>`
`PHONE_NUMBER_ID=<real WhatsApp phone number ID>`
`GRAPH_VERSION=v23.0`

Set Render's persistent disk mount to `/var/data`. Meta webhook callback: `https://YOUR-SERVICE.onrender.com/webhook`; use the same VERIFY_TOKEN and subscribe to the `messages` webhook field.

## Important accounting limitation
Unpaid is provisionally calculated as total FUND INR minus total PAID INR. USDT is tracked separately. This does not calculate GST, fees, commissions, tax, or currency reconciliation. Confirm the bookkeeping formula before relying on it for actual accounts or tax filing. Test with dummy data first.

Never expose Meta tokens or secrets. Rotate any token shown in screenshots. The app still needs real Meta credentials and deployment; it is not yet connected to your live number.

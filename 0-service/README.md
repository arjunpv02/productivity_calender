# Server (optional)
The apps work without this. Set it up only to share data between devices and with Claude.

- Events live in the Google Calendar of one Gmail account. Tasks and notes live in this service.
- Runs on Cloudflare Workers + D1 (free tier). Only the allowed Gmail can sign in.

## Set up once
Needs Node.js 20+. Run the commands in this folder.

1. Create a free Cloudflare account, then:
   ```
   npm install
   npx wrangler login
   npx wrangler d1 create calendar-widget     # paste the database_id into wrangler.toml
   npm run db
   npm run deploy                             # note the https://....workers.dev address
   ```
2. At console.cloud.google.com, signed in with your Gmail:
   - Create a project and enable **Google Calendar API**.
   - Set up the OAuth consent screen: **External**, scope `.../auth/calendar.events`, then **Publish app** (In production). In testing mode the sign-in expires every week.
   - Create an **OAuth client ID** of type **Web application** with redirect URI `https://YOUR-ADDRESS/google/callback`.
3. Store the three secrets (each command asks for the value):
   ```
   npx wrangler secret put ALLOWED_EMAIL
   npx wrangler secret put GOOGLE_CLIENT_ID
   npx wrangler secret put GOOGLE_CLIENT_SECRET
   ```
   Google shows an "unverified app" warning for your own app: Advanced > continue.

## Connect an app
Tap ☁ > enter the address > **Sign in with Google** > type the code into the app > **Connect**.
**Disconnect** stops syncing and keeps the data on the device.

## Connect Claude
- Settings > Connectors > **Add custom connector** > `https://YOUR-ADDRESS/mcp` > sign in with the same Gmail > **Allow**. (Tasks and notes.)
- Also turn on Claude's **Google Calendar** connector with the same Gmail. (Events.)

## Good to know
- Latest edit wins when the same item changes on two devices.
- Claude can add and change; a deleted task is kept in the database, a note goes to Recently Deleted.
- The app shows events from 1 year back to 2 years ahead. A multi-day event shows on its first day.
- A connected app checks for changes about every 30 seconds while open.
- To revoke everything: `npx wrangler d1 execute calendar-widget --remote --command "DELETE FROM kv"`

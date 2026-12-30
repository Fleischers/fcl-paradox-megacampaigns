# Handover — FCL Discord Bot (Stellaris Memory Vault + Campaign Companion)

> **Status:** Parked for a dedicated implementation session.  
> **Preferred Tech Stack:** **Node.js / TypeScript (`discord.js` v14+)** — the user is a Node.js developer, and a Discord bot is pure I/O where TypeScript + `discord.js` is best-in-class for readability, typing, and ecosystem support.

---

## 1. Reviving the Existing ~10-Year-Old FCL Bot

The server already has an old **FCL Bot** (offline ~10 years, previously likely hosted on Heroku).

### Checklist Before Writing Code
1. **Check Ownership:** Log into the [Discord Developer Portal](https://discord.com/developers/applications) with the Discord account that created the original FCL Bot.
2. **Reuse the Bot Identity:** If the application is still there, we can keep the exact same bot user (name, avatar, original join date, and existing server presence!):
   - Go to **Bot → Reset Token** to get a fresh token (never commit it — store in `.env`).
   - Enable required **Privileged Gateway Intents** (`Message Content Intent` only if reading message text; `Guilds` + `Guild Message Reactions` for reaction-based vaulting).
   - Update the OAuth2 invite URL with `bot` + `applications.commands` scopes so modern **Slash Commands** work in the server.
3. **Fresh Codebase (Don't Patch 10-Year-Old Code):** Discord moved to API v10, Slash Commands, and Gateway Intents years ago; legacy `discord.js` v8–v11 code won't run. Build a clean TypeScript `discord.js` v14 project in `src/fcl-discord-bot/` using the revived bot token.
4. **Hosting Options (Heroku killed its free tier in 2022):**
   - **Self-hosted / local PM2 or Docker** (fine if only needed during/after Sunday sessions).
   - **Oracle Cloud Always-Free ARM VM** (free 24/7, full control).
   - **Fly.io / Railway / Render** (simple Git-push deploy, ~$0–$5/mo for a tiny Node.js worker).
   - *(Alternative zero-server option: Discord HTTP Interactions on Cloudflare Workers — free 24/7 for slash commands, though reaction listeners require a persistent Gateway connection.)*

---

## 2. Core Features for the Megacampaign & Stellaris Memory Vault

### Phase 1 — MVP (Fastest Value, ~1 Evening)
1. **Open Memory Vault Submissions (High Player Engagement):**
   - **`/vault <category> <text> [era] [link]`** — Any player (or chronicler) logs a quote, artifact, meme, or event straight from Discord.
   - **`🌌` Reaction Capture (Context Menu or Reaction Listener):** Reacting with `🌌` (or right-click → *Apps → Save to Stellaris Vault*) on any message/screenshot/clip in `Мегакампанія #1: Середньовіччя` or `#хроніки-мегакампанії-1` captures the author, text, jump URL, and attachments.
   - Posts a fun public confirmation card (*"🌌 Sealed into the Stellaris Time Capsule!"*) to build hype — especially engaging for players who missed recent sessions.
2. **Semi-Secret GM Notes Layer:**
   - **`/gm-twist <vault_id> <secret_idea>`** (restricted to GM role / private `#gm-stellaris-vault` channel): records the secret mechanical twist, hidden dig-site ending, or crisis trigger without spoiling players in public channels!
3. **Storage / Repo Sync:**
   - Append entries into a clean JSON/Markdown queue (or push via GitHub API / local sync script straight into `campaign-2026-07-12-the-first/game-7-stellaris/memory-vault/INBOX.md`, keeping GM twists in a private channel or gitignored `GM_SECRETS.local.md`).

### Phase 2 — Nice-to-Have Campaign Automations (Optional Later)
- **Instant Stream Quote Search (`/quote <query> [game]`):** Search our permanent YouTube transcript archive (`src/twitch-highlights/archive/transcripts/*.json`, 27+ sessions and growing!) right inside Discord and reply with the matching Ukrainian quotes + clickable YouTube `&t=...s` links (e.g., `/quote деколонізація`, `/quote ведмідь`, `/quote бабка`).
- **Weekly Nomination Bridge:** Read emoji vote counts from Drop 2 (`#хроніки-мегакампанії-1`) before Sunday's session and auto-propose winners for `memory-vault/`.
- **Rule 1.6 Ultimatum Helper (`/ultimatum`):** Format a clean IC ultimatum card with in-game date tracking so 6-month war warnings never get lost in voice chat.
- **Session Check-In & Recap Poster:** Post the 3 weekly drops from `ISSUE_YYYY-MM-DD_DRAFT.md` cleanly via bot/webhook.

---

## 3. Suggested Architecture (`src/fcl-discord-bot/`)

```text
src/fcl-discord-bot/
├── package.json            # discord.js v14, dotenv, tsx / typescript
├── tsconfig.json
├── .env.example            # DISCORD_TOKEN, CLIENT_ID, GUILD_ID, VAULT_CHANNEL_ID, GM_CHANNEL_ID
└── src/
    ├── index.ts            # Gateway client + interaction/reaction routers
    ├── commands/
    │   ├── vault.ts        # /vault slash command (open submissions)
    │   ├── gm-twist.ts     # /gm-twist (GM-only private notes)
    │   └── save-message.ts # Message Context Menu ("Save to Stellaris Vault")
    └── storage/
        └── inbox.ts        # Writes clean Markdown bullets to INBOX.md or GitHub API
```

---

## 4. Open Questions for the Discord Bot Session

1. **Old FCL Bot status:** Did you find the old FCL Bot app in the Discord Developer Portal, or should we register a brand-new application?
2. **Hosting preference:** Always-on cloud (Fly.io / Railway / Oracle Free VM) vs. running locally on session days?
3. **Repo sync mode:** Should the bot write directly to a local checkout / GitHub repo (`memory-vault/INBOX.md` via GitHub token), or log to a dedicated Discord `#stellaris-vault-inbox` channel that we pull from periodically?
4. **Who can submit:** Open `/vault` + `🌌` reactions for all players, or GM/moderator-approved queue?

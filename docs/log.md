# Our own record of rides
`src/core/log.ts` sends what happens in the game to `/api/log` on our own address, `server/` keeps it. Open Analytics (docs/count.md) counts; this keeps every single visit, so that questions nobody thought of yet can be answered later.

**To look at it:** https://ridearoundsf.com/api/stats (for the owner, with a password). The buttons there download everything, one JSON object a line: visits, events, routes.

| table | one row is | in it |
|---|---|---|
| `visits` | one opening of the page | when, how long, number of the visitor and which visit of theirs, country, region, city, browser, system, device, where from, and `about`: screen, language, time zone, cores, memory, graphics card, connection, how long every part of the start took |
| `events` | something happened | milliseconds since the page opened, name, facts. All events of docs/count.md, and `state`, `hit`, `rescue`, `park`, `photo`, `foot`, `quality` with the place, `sample` (smoothness, every 16 s), `keys` (how often each key), `loaded` (how far the start got: `sky`, `flyable`, `open`, `here`), `console`, `trouble` (errors with their whole trace) |
| `steps` | every 2 s of moving | place in the game's metres, direction, speed, riding or walking |

- Recorded under the same conditions as the counter (`index.html`): on the real addresses, not for robots (`?count` lets a test through).
- The internet address gives the city (DB-IP's free database, CC BY 4.0, downloaded when the server is built) and is not written down.
- Kept 400 days, at most 20 GB. One file, `/data/log.sqlite` (SQLite), on a volume of the Dokploy application "Ride Around SF record".
- Limits against floods: 240 messages a minute from one address, 200 KB each.
- How smoothly it runs on phones also goes into the program's own log, a line every 16 s of riding (`smooth: visit 60 phone iOS webgl2 … 60 fps`), without a place.
- To publish a change of `server/`: push to `release`, then deploy that application. The game does not need it: if it is down, the game runs on and sends what it has later.

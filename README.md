# hive-home: the hive's start page

One page with a link to every project and app at home, grouped by category, with a short note on each and a live
up/down dot. Python standard library only, no build step.

| What | Where |
|---|---|
| Page | port 80 of the machine it runs on (meant for the home network: no login) |
| Code | `/opt/hive-home` on the hive; the service `hive-home` runs it in place as user `hivehome` on port 80 |
| Links | `links.json`, your own and not in git; `install.sh` starts it from `links.example.json` |

Install or update: `./install.sh` (checks `links.json` first). Tests: `python3 -m unittest discover`.

## Adding a project

Add an entry to `links` in `links.json`, then run `./install.sh`:

```json
{"cat": "personal", "name": "My new page", "icon": "🧩", "url": "http://192.168.1.16:8092/", "mine": true,
 "about": "One line on what it does"}
```

- `cat` is one of the `categories` ids; add a category there (name, emoji, colour, one line) if none fits.
- `mine: true` shows the "Built here" tag. `away` adds a second link for outside the house (Tailscale).
- `check` is the address tested for up/down when the page itself isn't a good test (for example a login redirect).
  `"check": false` skips it for pages whose firewall keeps the hive out (for example a server that only lets certain devices in); `why` says so on the
  card.
- Things without a page (scheduled jobs) get `where` in place of `url`, and no dot.

## How the dots work

The hive fetches each link's address every minute (8 at a time, 5 s timeout, certificates not checked because home
devices use their own). Any HTTP answer counts as up, a login refusal included. Only addresses in `links.json` are
ever fetched; the page cannot ask for others.

## Your own links

`links.json` holds your own projects and addresses, so it is in `.gitignore`. `links.example.json` shows the format
with made-up addresses (192.168.1.x, example.ts.net); `install.sh` copies it to `links.json` the first time, and the
page falls back to it when there is no `links.json`.

## License

MIT, see [LICENSE](LICENSE).

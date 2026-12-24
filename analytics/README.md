# Brainworks private analytics

On a trusted single-user Linux host with current rootful Docker Engine (28+), Compose v2 and Tailscale installed, copy this directory to a private location outside the web root. From that directory:

```sh
chmod 755 .
chmod 644 app.py dashboard.html
sudo install -d -o 65534 -g 65534 -m 700 data
docker compose config
docker compose up -d
curl -f http://127.0.0.1:8787/
```

Keep data/ outside version control. The database is in data/events.sqlite. Stop Compose before backing up the directory. Only local trusted users should have access: there is no separate dashboard password. Keep the Compose network isolated and do not enable Docker direct routing.

## Private access

On your workstation, substitute your SSH login and hostname:

```sh
ssh -N -L 127.0.0.1:8787:127.0.0.1:8787 user@server
```

Keep SSH running. Use the project's Analytics shortcut or open http://127.0.0.1:8787/ locally. Never publish 8787.

## Enable collection only when ready

On a dedicated Tailscale node, review Funnel permissions, existing routes and public hostname disclosure first. With current Tailscale, authorize Funnel if needed, then publish **only** the write listener:

```sh
tailscale funnel --bg http://127.0.0.1:8788
tailscale funnel status
```

Confirm the public HTTPS root gives 404 and only port 8788 is proxied. Use the resulting https://machine.tailnet.ts.net origin (no trailing slash) in the empty `origin` constant in `js/analytics.js` in the website repository and publish that change. The hostname is public, not a credential. Review local privacy/consent requirements before enabling. Visit the site and verify a POST /event returns 204 and increments views after dashboard refresh. To stop, clear the origin and republish, then run `tailscale funnel 443 off` on the dedicated node.

No cookies, raw IP addresses or full URLs are saved by the app. A tab storage flag estimates visits, not distinct people. Blocked storage prevents visit counting but not views. Browser region is a locale preference, not geolocation. Devices are estimates. Referring hostnames can contain sensitive subdomains. Events older than 366 calendar days are pruned on the next write. Privacy signals (DNT or GPC) disable tracking. The relay has its own network metadata handling. Offline events are lost. Origin checks reduce accidental submissions, not forged traffic. Monitor disk usage and traffic; disable Funnel if abused. This small service is intended for low traffic, not high-volume public ingestion.

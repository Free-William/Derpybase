# Serve: host views for people who sign in, with the rights rows enforced on the server

Tableau Server and the Power BI service do things a file on a desktop can't: sign people in, show each of them only
what they may see, let them share, keep the data fresh, and send it to them. This module does those on one machine,
with Python's standard library only, and everything that decides anything is rows.

![A hosted view for Pat: cells under the minimum are suppressed on the server, with comments, subscriptions and alerts below](../../docs/images/serve-view.png)

| Rows | What they decide |
|---|---|
| [`rows/settings.csv`](rows/settings.csv) | Session lifetime and idle limit, lockout, scrypt cost, the single sign-on proxy and who it trusts, who may frame a view, mail |
| [`rows/views.csv`](rows/views.csv) | The published views: which rights object each one is, which rows, which measure and grouping |
| [`rows/schedules.csv`](rows/schedules.csv) | What the scheduler runs (refresh, subscriptions, alerts) and how often |
| [`rows/terms.csv`](rows/terms.csv) | The dictionary for the rows the server writes: comments, subscriptions, alerts and every use |
| [rights rows](../rights/README.md) | Who may see which rows and columns and do what, unchanged |

## What it does

- **Sign-in.** Passwords are scrypt hashes with a salt each, compared in constant time; an unknown login costs the
  same work as a wrong password and gets the same answer. Five failures lock a login for fifteen minutes. Sessions
  end after an hour idle or eight hours at most; the cookie is HttpOnly and SameSite=Strict, and Secure over https.
- **Single sign-on through a proxy.** Put an identity-aware proxy in front (oauth2-proxy, Cloudflare Access, the
  Entra application proxy...) and list its address in `trusted_proxies`; its header names the person. A header from
  anywhere else is ignored. This is how Grafana and others take SAML and OpenID without speaking them.
- **Enforcement on the server.** A view's data is `rights.aggregate()` for the signed-in person: row rules, column
  rules and small-cell suppression (with the complementary cell) are applied before anything is sent. The browser
  gets cells, never the rows behind them. Grouping by a masked column is refused.
- **Sharing under four eyes.** Share needs the `share` capability and creates a *proposed* grant row, which grants
  nothing until someone with `set_rights` who didn't propose it approves it on the Approvals page.
- **Subscriptions and alerts.** Mailed as the subscriber may see the view, never as anyone else; an alert fires once
  per crossing and never on a suppressed or hidden cell. Mail goes to an outbox folder as `.eml` files, or to
  `smtp_host`.
- **Comments and usage.** Comments, subscriptions, alerts and every view, download, share and sign-in are rows
  through the kernel's gate. The Usage page counts them for people who hold `set_rights`.
- **Headers.** A Content-Security-Policy with no inline script (the page loads `viz.js` and `view.js` from the
  server), `nosniff`, no referrer, and `frame-ancestors` from a settings row, so embedding is a row too.

## Run it

```sh
python modules/serve/serve.py demo            # the rights demo world on http://127.0.0.1:8765, passwords printed once
python modules/serve/serve.py adduser LOGIN   # set a password for a login in serve-secrets/credentials.csv
python -m unittest modules/serve/test_serve.py
python modules/serve/mutate.py                # deliberate breaks, each must fail a test
```

## Open, said plainly

- **First pass, not reviewed by anyone outside the team.** Run it on a trusted network, behind TLS, until it has
  been. One thread owns the store, so it answers one request at a time.
- No built-in SAML or OpenID client (sign-in through a proxy only), no embed identity tokens, no mobile app.
- Refresh re-reads the store; scheduled pulls from an outside source are the data-io module's next step.
- Subscriptions send a text table with its receipt, not a picture.

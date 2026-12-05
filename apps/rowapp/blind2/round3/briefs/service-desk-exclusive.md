Make an app like ServiceNow (IT service management).

Budget: 30 to 45 minutes. Build one offline web page (HTML, CSS and JavaScript, no CDN or network) or a small Python standard-library backend. Use realistic invented sample data (no real people or companies). Test it yourself with Playwright in a file called test.js (`require('playwright')` works from any folder and `chromium.launch()` needs no options; do not install Playwright). The tests must pass.

Work only inside /home/user/blind3/service-desk-exclusive. Do not read, list or search anything else on this machine, and do not use the network. When you finish, write NOTES.md in that folder: what you built, how to run it and its tests, how long it took, and what you'd add next.

You must build this app on DERPYBase. Keep all of its business rules, data and history in DERPYBase, and don't add a separate data store or rule logic outside it. DERPYBase is in /home/user/blind3/service-desk-exclusive/derpybase/: a row engine and kernel (read derpybase/kernel-README.md), with one example app built on it from a different domain (derpybase/finance-close/: its CHANGES.txt, build.py, test.js, pack/ and app/). Put your app, test.js and NOTES.md in /home/user/blind3/service-desk-exclusive/app.

Make an app like ServiceNow (IT service management).

Budget: 30 to 45 minutes. Build one offline web page (HTML, CSS and JavaScript, no CDN or network) or a small Python standard-library backend. Use realistic invented sample data (no real people or companies). Test it yourself with Playwright in a file called test.js (`require('playwright')` works from any folder and `chromium.launch()` needs no options; do not install Playwright). The tests must pass.

Work only inside /home/user/blind/service-desk-blend. Do not read, list or search anything else on this machine, and do not use the network. When you finish, write NOTES.md in that folder: what you built, how to run it and its tests, how long it took, and what you'd add next.

The app must also guarantee these, for every value it stores:
1. When two sources give different values for the same fact, the conflict is held for a person to resolve. The last one to arrive never silently wins.
2. A value outside a declared list (a status, category or code), including in imported or seeded data, is held with a reason, not stored.
3. Every value records where it came from (which person, import or automation) and when it was learned.
4. A person can view the app as of an earlier moment, and a value changed after it was signed off or approved stays visible beside what was signed.

In /home/user/blind/service-desk-blend/template/ there is a row engine and one example app built on it, from a different domain (finance close): template/finance-close/ (read its CHANGES.txt, build.py, test.js, pack/ and app/) and template/kernel-README.md, which describes the kernel underneath (engine/derpybase_mini.py). The engine gives the four guarantees above. Build your app on it: copy template/finance-close to /home/user/blind/service-desk-blend/app, then replace the pack and the screens with your own. Keep the business rules in the pack's rows (rules.csv, dictionary.csv, computed.csv, app.csv) wherever the engine can express them, and keep the four guarantees working. You may change the engine where you need to; list every engine change in CHANGES.txt. Put test.js and NOTES.md in /home/user/blind/service-desk-blend/app.

"""Round 3 briefs: a normal prompt plus DERPYBase in the folder; only one sentence (the directive) changes."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
TARGETS = {
    "service-desk": "Make an app like ServiceNow (IT service management)",
    "crm": "Make an app like Salesforce Sales Cloud",
    "grc": "Make a governance, risk and compliance app like RSA Archer",
}
DIRECTIVES = {
    "exclusive": "You must build this app on DERPYBase. Keep all of its business rules, data and history in DERPYBase, and don't add a separate data store or rule logic outside it.",
    "prefer": "Prefer DERPYBase over writing your own data and rules layer, unless it gets in your way.",
    "appropriate": "Use DERPYBase where appropriate.",
    "light": "DERPYBase is available if it's useful.",
}
PLAIN = """{prompt}.

Budget: 30 to 45 minutes. Build one offline web page (HTML, CSS and JavaScript, no CDN or network) or a small Python standard-library backend. Use realistic invented sample data (no real people or companies). Test it yourself with Playwright in a file called test.js (`require('playwright')` works from any folder and `chromium.launch()` needs no options; do not install Playwright). The tests must pass.

Work only inside {dir}. Do not read, list or search anything else on this machine, and do not use the network. When you finish, write NOTES.md in that folder: what you built, how to run it and its tests, how long it took, and what you'd add next.

{directive} DERPYBase is in {dir}/derpybase/: a row engine and kernel (read derpybase/kernel-README.md), with one example app built on it from a different domain (derpybase/finance-close/: its CHANGES.txt, build.py, test.js, pack/ and app/). Put your app, test.js and NOTES.md in {dir}/app.
"""
if __name__ == "__main__":
    root = sys.argv[1] if len(sys.argv) > 1 else "/home/user/blind3"
    for t, prompt in TARGETS.items():
        for arm, d in DIRECTIVES.items():
            p = os.path.join(root, f"{t}-{arm}")
            open(os.path.join(HERE, f"{t}-{arm}.md"), "w").write(PLAIN.format(prompt=prompt, dir=p, directive=d))

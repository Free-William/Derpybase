// Generated from modules/pocket/rows/*.csv by `pocket.py bake`. Change the rows, not this file.
window.POCKET_ROWS = {
 "tiers": [
  {
   "tier": "look",
   "needs": "a paired phone",
   "when_locked": "allowed",
   "colour": "#7aa2f7",
   "meaning": "Read only. Shows what Derpy already shows on the PC's Home page; changes nothing."
  },
  {
   "tier": "do",
   "needs": "a paired phone",
   "when_locked": "refused",
   "colour": "#9ece6a",
   "meaning": "Small, reversible or contained actions: a note, a message to the team, a file that only gets planned (nothing loads until approved)."
  },
  {
   "tier": "sure",
   "needs": "a paired phone + your PIN",
   "when_locked": "refused",
   "colour": "#e0af68",
   "meaning": "Actions that change your store or wake an agent. The phone asks for your PIN every time; five wrong PINs lock the phone to look-only until you pair again at the PC."
  },
  {
   "tier": "brake",
   "needs": "a paired phone",
   "when_locked": "allowed",
   "colour": "#f7768e",
   "meaning": "Stopping things. Always allowed, even from a locked phone, because stopping is the safe direction."
  },
  {
   "tier": "never",
   "needs": "your own hands at the PC",
   "when_locked": "refused",
   "colour": "#565f89",
   "meaning": "Never through the phone: installs, deletes, settings, running commands, opening files. The phone shows them greyed with 'do this at your PC'."
  }
 ],
 "verbs": [
  {
   "verb": "glance",
   "tier": "look",
   "kind": "home",
   "target": "GET /api/status",
   "args": "",
   "pick": "version,user,plans[name|rows|source],exports[name|format|files|rows],badges,agents[app|here|wakes|signed_in|tool],store,studio,first_run",
   "label": "Glance",
   "screen": "home",
   "meaning": "What the PC's Derpy is doing: plans waiting, recent exports, agents and badges."
  },
  {
   "verb": "plan",
   "tier": "look",
   "kind": "home",
   "target": "GET /api/plan/{name}",
   "args": "name",
   "pick": "name,rows,source",
   "label": "Open a plan",
   "screen": "needs",
   "meaning": "One planned file: each column, its proposed meaning and whether it's approved."
  },
  {
   "verb": "job",
   "tier": "look",
   "kind": "home",
   "target": "GET /api/jobs/{id}?since={since}",
   "args": "id,since",
   "pick": "",
   "label": "Watch a job",
   "screen": "needs",
   "meaning": "The visible pipeline of a running job, step by step."
  },
  {
   "verb": "door",
   "tier": "look",
   "kind": "home",
   "target": "POST /api/door",
   "args": "",
   "pick": "installed,offer[profile|enabled|stopped|targets|live_passes]",
   "label": "Door status",
   "screen": "door",
   "meaning": "Whether the little door is installed, switched on, stopped, and its live passes."
  },
  {
   "verb": "inbox",
   "tier": "look",
   "kind": "derpy",
   "target": "inbox",
   "args": "",
   "pick": "",
   "label": "Team talk",
   "screen": "talk",
   "meaning": "The newest messages on the link between your computers and agents."
  },
  {
   "verb": "devices",
   "tier": "look",
   "kind": "pocket",
   "target": "devices",
   "args": "",
   "pick": "",
   "label": "Paired phones",
   "screen": "me",
   "meaning": "Which phones are paired with this PC, when each was last seen, and which is locked."
  },
  {
   "verb": "say",
   "tier": "do",
   "kind": "derpy",
   "target": "say --from pocket -- {text}",
   "args": "text,to",
   "pick": "",
   "label": "Say",
   "screen": "talk",
   "meaning": "Post a message to the team on the link, signed as this PC with 'pocket' as the sender."
  },
  {
   "verb": "note",
   "tier": "do",
   "kind": "pocket",
   "target": "note",
   "args": "text",
   "pick": "",
   "label": "Leave a note",
   "screen": "drop",
   "meaning": "Drop a short note into the workspace's pocket-inbox folder for you or your agents to pick up. Never runs anything."
  },
  {
   "verb": "send-file",
   "tier": "do",
   "kind": "home",
   "target": "POST /api/upload",
   "args": "name,data",
   "pick": "",
   "label": "Send a small file",
   "screen": "drop",
   "meaning": "Send a small file (up to 32 KB through the postbox) to drop-files-here. Derpy only plans it: nothing loads until a column is approved."
  },
  {
   "verb": "studio",
   "tier": "do",
   "kind": "home",
   "target": "POST /api/studio",
   "args": "",
   "pick": "",
   "label": "Rebuild Studio",
   "screen": "home",
   "meaning": "Rebuild the Studio page on the PC from what's approved right now."
  },
  {
   "verb": "export",
   "tier": "do",
   "kind": "home",
   "target": "POST /api/export",
   "args": "format",
   "pick": "",
   "label": "Send out",
   "screen": "home",
   "meaning": "Export the store to a format on the PC (xlsx, csv, parquet, sqlite). The files stay on the PC."
  },
  {
   "verb": "approve",
   "tier": "sure",
   "kind": "home",
   "target": "POST /api/approve",
   "args": "name,approvals,load",
   "pick": "",
   "label": "Approve columns",
   "screen": "needs",
   "meaning": "Approve chosen columns of a plan (and load them through the kernel's gate if asked). Needs your PIN."
  },
  {
   "verb": "wake",
   "tier": "sure",
   "kind": "derpy",
   "target": "agents --wake {on} {app}",
   "args": "on,app",
   "pick": "",
   "label": "Wake an agent",
   "screen": "home",
   "meaning": "Turn an agent's five-minute wake timer on or off. Needs your PIN."
  },
  {
   "verb": "door-resume",
   "tier": "sure",
   "kind": "home",
   "target": "POST /api/door/stop",
   "args": "on",
   "pick": "installed,offer[profile|enabled|stopped|targets|live_passes]",
   "label": "Resume the door",
   "screen": "door",
   "meaning": "Lift a Stop on the little door. Needs your PIN; stopping it never does."
  },
  {
   "verb": "stop",
   "tier": "brake",
   "kind": "home",
   "target": "POST /api/door/stop",
   "args": "on",
   "pick": "installed,offer[profile|enabled|stopped|targets|live_passes]",
   "label": "Stop the door",
   "screen": "door",
   "meaning": "Stop the little door now. Always allowed."
  },
  {
   "verb": "lock-me",
   "tier": "brake",
   "kind": "pocket",
   "target": "lock-me",
   "args": "",
   "pick": "",
   "label": "Lock this phone",
   "screen": "me",
   "meaning": "Lock this phone to look-only at once, for when you lend it out or think it's lost."
  },
  {
   "verb": "install",
   "tier": "never",
   "kind": "",
   "target": "",
   "args": "",
   "pick": "",
   "label": "Install or update",
   "screen": "",
   "meaning": "Installing, updating or adding options happens at the PC."
  },
  {
   "verb": "delete",
   "tier": "never",
   "kind": "",
   "target": "",
   "args": "",
   "pick": "",
   "label": "Delete files",
   "screen": "",
   "meaning": "Deleting files never goes through the phone."
  },
  {
   "verb": "run",
   "tier": "never",
   "kind": "",
   "target": "",
   "args": "",
   "pick": "",
   "label": "Run a command",
   "screen": "",
   "meaning": "The phone can't run commands or scripts on the PC. Nothing in this list takes a command line."
  },
  {
   "verb": "reveal",
   "tier": "never",
   "kind": "",
   "target": "",
   "args": "",
   "pick": "",
   "label": "Open files or folders",
   "screen": "",
   "meaning": "Opening files and folders on the PC is for the PC."
  },
  {
   "verb": "settings",
   "tier": "never",
   "kind": "",
   "target": "",
   "args": "",
   "pick": "",
   "label": "Change settings or keys",
   "screen": "",
   "meaning": "Keys, pairing and settings change at the PC: pair and revoke happen there."
  }
 ],
 "screens": [
  {
   "screen": "home",
   "order": "1",
   "label": "Glance",
   "icon": "◉",
   "shows": "The PC's pulse (last check-in), what needs you, agents and recent work",
   "empty": "Nothing waiting. Your PC is calm."
  },
  {
   "screen": "needs",
   "order": "2",
   "label": "Needs you",
   "icon": "!",
   "shows": "Plans waiting for approval; each column with its proposed meaning; approve with PIN",
   "empty": "Nothing needs you right now."
  },
  {
   "screen": "talk",
   "order": "3",
   "label": "Talk",
   "icon": "✎",
   "shows": "Team talk on the link, newest last; say something (dictation where the phone has it)",
   "empty": "No messages on the link yet."
  },
  {
   "screen": "drop",
   "order": "4",
   "label": "Drop",
   "icon": "⇣",
   "shows": "Leave a note or send a small file; both only land in the workspace",
   "empty": "Drop a note or a small file for your PC."
  },
  {
   "screen": "door",
   "order": "5",
   "label": "Door",
   "icon": "▣",
   "shows": "The little door: on or off, stopped or not, live passes; the Stop button",
   "empty": "The little door isn't installed on this PC."
  },
  {
   "screen": "me",
   "order": "6",
   "label": "This phone",
   "icon": "☺",
   "shows": "Paired phones, this phone's lock, PIN tries left, look and sound settings",
   "empty": ""
  }
 ],
 "looks": [
  {
   "look": "dock",
   "label": "Dock",
   "nav": "bottom tabs",
   "shape": "soft cards",
   "palette": "#0f1220,#1a1f35,#e6e9ff,#7aa2f7",
   "motion": "ease-out slides; ring pulse",
   "sound": "soft blips",
   "hand": "either",
   "meaning": "A calm, conventional phone app: tabs along the bottom, cards stacked, the PC's pulse ring always on top."
  },
  {
   "look": "orbit",
   "label": "Orbit",
   "nav": "thumb wheel",
   "shape": "round chips on a ring",
   "palette": "#fdf6e3,#efe6cc,#3b3024,#d3542b",
   "motion": "spring pops; orbiting dots",
   "sound": "wooden clicks",
   "hand": "one thumb",
   "meaning": "A one-thumb wheel at the bottom right: screens orbit the pulse, panels slide up from the wheel and leave the pulse visible."
  }
 ],
 "limits": {
  "envelope_bytes": 65536,
  "file_bytes": 32768,
  "reply_bytes": 49152,
  "pad_bytes": 256,
  "ttl_seconds": 86400,
  "mailbox_items": 200,
  "clock_skew_seconds": 600,
  "pin_tries": 5,
  "pair_minutes": 10,
  "poll_seconds": 25,
  "pin_rounds": 150000,
  "max_mailboxes": 16,
  "max_wait_seconds": 30,
  "relay_response_bytes": 2097152,
  "relay_per_minute": 240
 }
};

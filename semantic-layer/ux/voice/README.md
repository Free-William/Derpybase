# Voice: talk to the agents

Hold a button, say it, let go: it goes to the home you picked, and the answer comes back in that home's voice, captioned word by word. It works with a controller, a keyboard, a mouse or a finger, and typing always works too.

| Do this | Controller | Keyboard | Pointer |
|---|---|---|---|
| Talk | hold **LB**, let go to send | hold **Alt+V** | press and hold the mic (a quick tap starts, a second tap sends) |
| Pick who hears you | hold **LT**, lean the right stick at a home, let go | hold **Alt+W**, arrow keys, let go | click the who chip, click a wedge |
| Drop what you said | pull **LT** while holding LB | **Esc** | say "never mind" |

You can also say "talk to Rivet …", "say that again", "slower please" or "stop talking" ([phrases.csv](rows/phrases.csv)).

**Try it:** open [`demo.html`](demo.html) from disk. *Practice line* feeds a scripted sentence word by word, so the whole flow runs without a microphone; *Controller* shows the pad on screen. Clips: `voice-nova.mp4` (controller, Nova look), `voice-walkie.mp4` (same script, Walkie look) and `voice-pair.mp4` in the project's `voice/` files.

## Privacy, as rows

Nothing listens unless a talk control is held or tapped on. [engines.csv](rows/engines.csv) is the ladder, tried in order:

1. **Speech on this computer**: the browser's recognizer with `processLocally` on. Audio stays on the computer. If the language needs a one-time download, the panel offers it.
2. **Whisper in this tab**: OpenAI's Whisper (base, MIT) run by Transformers.js inside the page after a one-time model download; the audio never leaves the tab.
3. **Your browser's speech service**: the default recognizer, which in Chrome and Edge sends audio to the browser maker. Used only after the person ticks "Yes, send my voice there".
4. **Typing**: always there.

Replies are spoken only with voices marked `localService` unless the person ticks *Online voices*. Captions can't be turned off while speech is on, and *Captions only* turns sound off entirely.

## Made of rows

| Rows | What they hold |
|---|---|
| [settings.csv](rows/settings.csv) | hold or toggle, language, timeouts, rumble, wheel dead zone, fold delay |
| [engines.csv](rows/engines.csv) | the privacy ladder above, in and out |
| [speakers.csv](rows/speakers.csv) | each home: name, question, colours, how it sounds (pitch, rate, preferred voices, earcon) and **sound-alikes** (Whisper hears Rivet as "Ribbit"). `test_rows.py` keeps names, questions and colours equal to the communities' own [homes.csv](../../../modules/switchboard/communities/rows/homes.csv) and [palette.csv](../../../modules/switchboard/communities/rows/palette.csv) |
| [bindings.csv](rows/bindings.csv) | controller, keyboard and pointer controls |
| [phrases.csv](rows/phrases.csv) | things you can say that act instead of being sent |
| [states.csv](rows/states.csv) | idle, listening, heard, thinking, speaking, missed, dropped, blocked: caption and sound for each |
| [looks.csv](rows/looks.csv) | **Nova** (an original sci-fi HUD orb, full radial wheel centred on screen, cutscene subtitles) and **Walkie** (paper radio drawer on the right edge that pops out while you talk, a half-fan wheel hugging the edge, speech bubbles) |
| [errors.csv](rows/errors.csv) | what the person is told when there is no microphone, it is refused, silent, or the engine can't run; shown the moment it happens |
| [replies.csv](rows/replies.csv) | the stand-in's lines when no agent is connected: it repeats what it heard and never claims work was done |
| [practice.csv](rows/practice.csv), [clips/script.csv](clips/script.csv) | practice lines and the recorded clip's script |

`python build.py` writes `rows.js`; it stops, naming the row, when a home has no speaker, a binding or phrase names an unknown action, a state is missing, two engines share an order, or every engine needs a yes.

## Putting it on a page

```html
<script src="voice/rows.js"></script><script src="feel/feel.js"></script><script src="voice/voice.js"></script>
<link rel="stylesheet" href="voice/voice.css">
```

- **Own the conversation:** listen for `derpy-voice-say` (`detail: {text, to, home, typed}`), call `preventDefault()`, then `VOICE.answer(text, from)`. Without a host the stand-in answers.
- **Own the controller:** a page with its own gamepad loop calls `VOICE.padButton('LB'|'LT', down)`; the kit then stops reading buttons and only reads the right stick while its wheel is open. LB and LT are agreed with Studio's suite controller map (the suite keeps A, B, X, Y, RB, RT, Start, Back and both sticks otherwise).
- Events: `derpy-voice-state` (`state, to, from, why`) and `derpy-voice-look`. Sound goes through `FEEL.play` and its one remembered switch.

## Checks

```
node semantic-layer/ux/voice/test_voice.js        # 61 checks, stand-in mic, voices and pad
python tools/mutate/run.py semantic-layer/ux/voice  # 15 deliberate breaks, all must be caught
python semantic-layer/ux/voice/build.py --check
```

**Gamer check** (U4), against console radial menus (Apex Legends' ping wheel, Destiny's emote wheel, GTA V's weapon wheel; nothing copied from any of them), Discord and walkie-talkie push-to-talk, and cutscene subtitles: hold-to-talk with press feedback and controller rumble, a wheel that blooms and ticks per wedge, words animating in as heard, karaoke-lit replies, state at a glance in the orb or bar, optional sound through FEEL, reduced motion honoured, keyboard and pointer for everything.

**Tried on BEAST** (12-16, Chrome 159, a sound file standing in for a voice, cloud unticked): *Speech on this computer* downloaded in about 5 s, showed words live and routed "talk to Rivet"; the reply started within 1.1 s in a local Windows voice. *Whisper in this tab*: about 296 MB with a graphics card (0.7 s from letting go to text) or 82 MB without (2.2 s). Fixed from that run: sound-alikes, a missing mic found before listening, mic errors shown at once, readable text on every home colour (checked at 4.5:1 in both looks), Whisper remembered after its first download, *Use this* to pick any ready engine, measured sizes, local voices spread across homes before any repeat, long status text wrapping.

**Later (Will, 12-17: an option, not a blocker):** a real voice into a real microphone, hearing the replies, and a real pad (BEAST has neither mic nor pad); hooked into Studio's suite (its pad loop is being built), Campfire's relay (PR 335) or the Personal Derpy phone app; 

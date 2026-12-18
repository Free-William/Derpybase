# ChatGPT, round R1

Run on BEAST on 2026-12-18 (UTC) in the ChatGPT Windows desktop app, model shown as "6.3 Astra Pro", one fresh chat per packet. The packet went in as a paste, which the app turned into an attached text file. Each reply was saved as it was given.

- The app attached a local "Derpybase" folder to the first new chat. I took it off before sending, so no chat had a folder attached.
- In every chat ChatGPT used its own Library tool, and the meanings chat lists a replies.jsonl among its files. None of its 88 lines match the bare packet's replies, so nothing was copied over, but I can't rule out that it saw the earlier file.
- The bare and meanings packets came back as files. Explain and Pip came back as code blocks.
- The meanings packet failed twice with "Resume stream unavailable" before a third fresh chat answered it. The failed chats never produced an answer.

| file | sha256 |
|---|---|
| packet-derpish-pip.md | 7543b28a92ce1484bd0ee73b911d5933e2e1e9eb32f7d0291684a9cec25aed41 |
| packet-savant-explain.md | e2590648a596fdf72b5b6afabd4bca3a4d936803d0a576137f93620b72c4e9f2 |
| packet-savant-tiles-bare.md | a6197ea0ba65d212da0e7aabe2767aff511d071d8270a60ba2d5db0410686b84 |
| packet-savant-tiles-meanings.md | d70843d8addf9d44786261fc9bbe1a8b1a95bb919bd1b713136cbcae9fb79bca |
| replies-explain.jsonl | 3b30d706a9ebfc4595a48e4cf803dafffce5bed4b1aacf65790e2420b2fd1cc6 |
| replies-pip.jsonl | 2e562c18625b8586dcd08a8f71a5ecca2390f34601d9535a58b7fcbf75669235 |
| replies-tiles-bare.jsonl | d36e14976b656157f449679ac9d7488af88c6d0d09350e23ecc288aaaf82d16b |
| replies-tiles-meanings.jsonl | 02b7f96186eee13f37025beee601e9658574edaf28aab16f816abe8c36883d56 |

Moved 2026-12-18 by the cloud-trials thread: the four replies files now live in `../replies/chatgpt-<suite>.jsonl` (same bytes, same sha256), so the rescore test covers them.

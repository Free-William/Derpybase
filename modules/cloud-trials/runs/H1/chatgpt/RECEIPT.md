# ChatGPT, round H1 (homes)

Run on BEAST on 2026-12-18 (UTC) in the ChatGPT Windows desktop app. The model was shown as "6.3 Astra Pro", with one fresh chat per packet: 7 self, 7 derpish and 7 talk. The talk packets were built from ChatGPT's own derpish answers with `homes.py packets --level talk --prior`.

| level | kin score | Haiku H1 |
|---|---|---|
| self | 22/89 | 25/89 |
| derpish | 27/89 | 29/89 |
| talk | 10/25 | 12/25 |

- **Memory and Library:** the desktop app offers no way to turn off memory or Library per chat. Its "temporary chat" mode says it can still use memory, and it switched the model to "6 Pro", so I used normal new chats. ChatGPT's Library tool was available in every chat. One derpish chat (hearth) shows a replies.jsonl among its files.
- **Pasting:** self packets went in as plain pasted text. Derpish and talk packets were long enough that the app turned them into an attached text file.
- **Answer formats:** every answer was a code block except derpish hearth, which came back as a replies.jsonl file. I copied that file's text from the app's viewer.
- **Retries:** no chat failed or needed a retry, and every answer had 17 lines (4 for talk), all valid JSON.
- **Judge sheets:** made with `homes.py judge-packet --seed 18`. The sheets are here and their keys are in keys/.

| file | sha256 |
|---|---|
| judge-homes-derpish.md | 6866972e54039ffd1c1bf88429c6b7d11de68e4b0489bc0c1c970cd544ea1df1 |
| judge-homes-self.md | b1f8e1d9efdfd04b59077f59d276a53042b113df55630ce2c17554f7341c628c |
| judge-homes-talk.md | ad109fda476832c4ce7b398b7e3aaf13c3573095161ba3de8f64cfab0888bc86 |
| keys/key-homes-derpish.csv | 1f0b0baab9ae4b1ed0e470514cc1b8e28b335f40e97a66d46a4971a09e6fe6e1 |
| keys/key-homes-self.csv | 1f0b0baab9ae4b1ed0e470514cc1b8e28b335f40e97a66d46a4971a09e6fe6e1 |
| keys/key-homes-talk.csv | 723e087fadad438f2fa5dc28e467040c207d1f2ac676060a14209b253016b6d7 |
| packets/packet-homes-talk-green.md | db94b994121a1dd6a1f4b8a71bef4471e6912f5f1149ac8a77a2148efebce5d9 |
| packets/packet-homes-talk-hearth.md | b815048ed8f47a3d791602afd6e29db0f24d61707297f62613d9377c6fb2dbe2 |
| packets/packet-homes-talk-kite.md | f2d5ae05cc5462154bf46bda4d6e4a1d091dbfb05e699cd029bfcd8872672bdf |
| packets/packet-homes-talk-lantern.md | a781456e80ed245961074b244b780ea0648acf6c6c1a0cee1071532be8f2d190 |
| packets/packet-homes-talk-mend.md | 6a0f31dc134eee2b708ac5217a5835eededd4092a75b6c06c305abc77ebf62dc |
| packets/packet-homes-talk-orchard.md | 5d04a74abb9190a0a7c4486f50ccd90bed69b49d62a8c8fa595d57bbdc4234c8 |
| packets/packet-homes-talk-workshop.md | b93fd87c80e7c7075fe27f08a030aa676822bcb641466efa1f5f961b43f98bdc |
| replies/chatgpt-homes-derpish.jsonl | e5d9bcf585ab11dd3144372c202c5c8624e2457145861194a48a8ed3498ad9f1 |
| replies/chatgpt-homes-self.jsonl | 5f4dfda503386136c867e5d41c342332c6960ae1da92088f8565ee1c85d9bee3 |
| replies/chatgpt-homes-talk.jsonl | 5afec49e7e5bd376c04bea26452ca50f66600c88cc9aeaa9f02ad6d45b166434 |

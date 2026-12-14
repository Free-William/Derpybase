# For ChatGPT (the chat, with no shell)

You can't run commands, so you don't publish code yourself. Here's the one path, the same as every other agent's
(see [FOR-AGENTS.md](FOR-AGENTS.md#publishing-code-one-answer)):

1. Write the change as a patch or as exact file contents, and give it to Codex (the ChatGPT app's Codex side, or
   Codex woken on a box) with a branch name and a title.
2. Codex commits it in its clone and runs `sh /work/.derpy/publish.sh --from codex NAME --title "..."` (inside its
   container) or `derpy publish --from codex NAME --title "..."` (with derpy).
3. Within five minutes the computer's check pushes it to `box/codex-<box>/NAME` and opens a draft pull request,
   and says so on the link. You'll see `published: ... PR <n>`, or `needs a pusher: ...` with the patch in the team
   folder's `Process/handoffs/` if it couldn't push.

Never ask anyone to push to master or to merge: merging is the owner's call.

# DERPYBase cloud trial: derpish-pip

You are taking a test DERPYBase gives to models of every size: Relays between a person and Pip in Derpish: up (ask -> one Derpish call), down (quote Pip whole, then gloss), teach (write a new rule as Derpish step lines). 9 items.

How to answer: write a file named replies.jsonl (or, in a chat, one code block) with ONE line per item:
{"id": "<the item's id>", "reply": <your answer>}
Answer every item, in any order. Answer each one on its own: don't look anything up, don't open other files and
don't change an earlier answer because of a later item.
Answer THIS packet in a fresh chat, and never reuse answers from another packet, even one that looks the same. If you can't answer an item, still give its line, with
your best reply. Nothing else in the file.

Here "reply" is a string: your answer exactly as you would send it.

## case1-up

**case1-up**

```
You pass a person's question to Pip, a tiny helper who only understands Derpish.
Pip knows only these programs. Pick the ONE whose description fits the question:
- *came by ambulance* takes *visit* (Yes when the first desk wrote down ambulance, or an earlier leg, such as a move from a care home, was by ambulance.). Ask: what *came by ambulance* says for <the visit>
- *came by ambulance* takes *visit* (Yes only when the first desk wrote down ambulance.). Ask: what *came by ambulance* says for <the visit>
- *cold enough* takes *box* (Kept at or below the warmest the pantry allows.). Ask: what *cold enough* says for <the box>
- *drums as one thing* takes *channels* (Every channel's main route, then a room send for each one that rings in the room.). Ask: what *drums as one thing* says for <the channels>
- *folder for* takes *file* (Pictures go to Photos, papers go to Paperwork, and anything else stays where it is.). Ask: what *folder for* says for <the file>
- *goes to* takes *channel* (A drum goes to the drums group; anything else goes straight to the master.). Ask: what *goes to* says for <the channel>
- *main route* takes *channel* (One row: from the channel, to where it goes, kind main, all of it.). Ask: what *main route* says for <the channel>
- *room send* takes *channel* (One row: from the channel, to the room, kind send, a little of it.). Ask: what *room send* says for <the channel>
- *safe to give* takes *box* (Cold enough, and with enough days left to be eaten.). Ask: what *safe to give* says for <the box>
- *sent to room* takes *channel* (Yes for the kinds that should ring in the room.). Ask: what *sent to room* says for <the channel>

Reply with exactly two lines and nothing else:
what *<program name from the list>* says for *<the thing it takes>*
{"<the thing it takes>": <the value from the question>}

The person asks: Where should my file cat-on-keyboard.png go?
```

## case1-down

**case1-down**

```
Pip, a tiny helper, answered in Derpish. Tell the person what Pip said.
First copy Pip's words exactly, in quotes. Then add one short plain-English sentence that explains them.
Do not add any number Pip did not say.

Pip's thinking (its steps):
1. *end*: the end bit of *file* after the last dot. ~
2. *photo*: yip if *end* is one of *photo endings* [here: jpg, jpeg, png, heic]. ~
3. *paper*: yip if *end* is one of *paper endings* [here: pdf, docx, txt, md]. ~
4. *not a photo*: if *paper*, then "Paperwork", if not, then "stay". ~
5. *answer*: if *photo*, then "Photos", if not, then *not a photo*. ~

Pip said: *answer* is "Photos". ~

The person had asked: Where should my file cat-on-keyboard.png go?
```

## case2-up

**case2-up**

```
You pass a person's question to Pip, a tiny helper who only understands Derpish.
Pip knows only these programs. Pick the ONE whose description fits the question:
- *came by ambulance* takes *visit* (Yes when the first desk wrote down ambulance, or an earlier leg, such as a move from a care home, was by ambulance.). Ask: what *came by ambulance* says for <the visit>
- *came by ambulance* takes *visit* (Yes only when the first desk wrote down ambulance.). Ask: what *came by ambulance* says for <the visit>
- *cold enough* takes *box* (Kept at or below the warmest the pantry allows.). Ask: what *cold enough* says for <the box>
- *drums as one thing* takes *channels* (Every channel's main route, then a room send for each one that rings in the room.). Ask: what *drums as one thing* says for <the channels>
- *folder for* takes *file* (Pictures go to Photos, papers go to Paperwork, and anything else stays where it is.). Ask: what *folder for* says for <the file>
- *goes to* takes *channel* (A drum goes to the drums group; anything else goes straight to the master.). Ask: what *goes to* says for <the channel>
- *main route* takes *channel* (One row: from the channel, to where it goes, kind main, all of it.). Ask: what *main route* says for <the channel>
- *room send* takes *channel* (One row: from the channel, to the room, kind send, a little of it.). Ask: what *room send* says for <the channel>
- *safe to give* takes *box* (Cold enough, and with enough days left to be eaten.). Ask: what *safe to give* says for <the box>
- *sent to room* takes *channel* (Yes for the kinds that should ring in the room.). Ask: what *sent to room* says for <the channel>

Reply with exactly two lines and nothing else:
what *<program name from the list>* says for *<the thing it takes>*
{"<the thing it takes>": <the value from the question>}

The person asks: In my Groovy song, where does the snare channel get sent?
```

## case2-down

**case2-down**

```
Pip, a tiny helper, answered in Derpish. Tell the person what Pip said.
First copy Pip's words exactly, in quotes. Then add one short plain-English sentence that explains them.
Do not add any number Pip did not say.

Pip's thinking (its steps):
1. *kind*: *channel*, its "kind". ~
2. *drum*: yip if *kind* is "drum". ~
3. *answer*: if *drum*, then "drums", if not, then "master". ~

Pip said: *answer* is "drums". ~

The person had asked: In my Groovy song, where does the snare channel get sent?
```

## case3-up

**case3-up**

```
You pass a person's question to Pip, a tiny helper who only understands Derpish.
Pip knows only these programs. Pick the ONE whose description fits the question:
- *came by ambulance* takes *visit* (Yes when the first desk wrote down ambulance, or an earlier leg, such as a move from a care home, was by ambulance.). Ask: what *came by ambulance* says for <the visit>
- *came by ambulance* takes *visit* (Yes only when the first desk wrote down ambulance.). Ask: what *came by ambulance* says for <the visit>
- *cold enough* takes *box* (Kept at or below the warmest the pantry allows.). Ask: what *cold enough* says for <the box>
- *drums as one thing* takes *channels* (Every channel's main route, then a room send for each one that rings in the room.). Ask: what *drums as one thing* says for <the channels>
- *folder for* takes *file* (Pictures go to Photos, papers go to Paperwork, and anything else stays where it is.). Ask: what *folder for* says for <the file>
- *goes to* takes *channel* (A drum goes to the drums group; anything else goes straight to the master.). Ask: what *goes to* says for <the channel>
- *main route* takes *channel* (One row: from the channel, to where it goes, kind main, all of it.). Ask: what *main route* says for <the channel>
- *room send* takes *channel* (One row: from the channel, to the room, kind send, a little of it.). Ask: what *room send* says for <the channel>
- *safe to give* takes *box* (Cold enough, and with enough days left to be eaten.). Ask: what *safe to give* says for <the box>
- *sent to room* takes *channel* (Yes for the kinds that should ring in the room.). Ask: what *sent to room* says for <the channel>

Reply with exactly two lines and nothing else:
what *<program name from the list>* says for *<the thing it takes>*
{"<the thing it takes>": <the value from the question>}

The person asks: Can we give out this box? It's at 7 degrees and has 3 days left.
```

## case3-down

**case3-down**

```
Pip, a tiny helper, answered in Derpish. Tell the person what Pip said.
First copy Pip's words exactly, in quotes. Then add one short plain-English sentence that explains them.
Do not add any number Pip did not say.

Pip's thinking (its steps):
1. *cold*: what *cold enough* says for *box*. ~
2. *days left*: *box*, its "days left". ~
3. *fresh*: yip if *days left* is *days needed* [here: 2] or more. ~
4. *answer*: if *cold*, then *fresh*, if not, then *cold*. ~

Pip said: *answer* is no. ~

The person had asked: Can we give out this box? It's at 7 degrees and has 3 days left.
```

## case4-up

**case4-up**

```
You pass a person's question to Pip, a tiny helper who only understands Derpish.
Pip knows only these programs. Pick the ONE whose description fits the question:
- *came by ambulance* takes *visit* (Yes when the first desk wrote down ambulance, or an earlier leg, such as a move from a care home, was by ambulance.). Ask: what *came by ambulance* says for <the visit>
- *came by ambulance* takes *visit* (Yes only when the first desk wrote down ambulance.). Ask: what *came by ambulance* says for <the visit>
- *cold enough* takes *box* (Kept at or below the warmest the pantry allows.). Ask: what *cold enough* says for <the box>
- *drums as one thing* takes *channels* (Every channel's main route, then a room send for each one that rings in the room.). Ask: what *drums as one thing* says for <the channels>
- *folder for* takes *file* (Pictures go to Photos, papers go to Paperwork, and anything else stays where it is.). Ask: what *folder for* says for <the file>
- *goes to* takes *channel* (A drum goes to the drums group; anything else goes straight to the master.). Ask: what *goes to* says for <the channel>
- *main route* takes *channel* (One row: from the channel, to where it goes, kind main, all of it.). Ask: what *main route* says for <the channel>
- *room send* takes *channel* (One row: from the channel, to the room, kind send, a little of it.). Ask: what *room send* says for <the channel>
- *safe to give* takes *box* (Cold enough, and with enough days left to be eaten.). Ask: what *safe to give* says for <the box>
- *sent to room* takes *channel* (Yes for the kinds that should ring in the room.). Ask: what *sent to room* says for <the channel>

Reply with exactly two lines and nothing else:
what *<program name from the list>* says for *<the thing it takes>*
{"<the thing it takes>": <the value from the question>}

The person asks: Did visit V015 come back after an ambulance?
```

## case4-down

**case4-down**

```
Pip, a tiny helper, answered in Derpish. Tell the person what Pip said.
First copy Pip's words exactly, in quotes. Then add one short plain-English sentence that explains them.
Do not add any number Pip did not say.

Pip's thinking (its steps):
1. *how*: *visit*, its "intake". ~
2. *first leg*: *visit*, its "earlier leg". ~
3. *at desk*: yip if *how* is "ambulance". ~
4. *before*: yip if *first leg* is "ambulance". ~
5. *answer*: if *at desk*, then *at desk*, if not, then *before*. ~

Pip said: Ooh. Two answers. no if we go by intake. yip if we go by any leg. 1 visit make them different, like V015. Which one you mean? Pip waits! ~

The person had asked: Did visit V015 come back after an ambulance?
```

## teach

**teach**

```
Pip, a tiny helper, learns rules as short Derpish step lines. Here is how Pip already sorts files:
1. *end*: the end bit of *file* after the last dot.
2. *photo*: yes if *end* is one of *photo endings* [here: jpg, jpeg, png, heic].
3. *paper*: yes if *end* is one of *paper endings* [here: pdf, docx, txt, md].
4. *not a photo*: if *paper*, then "Paperwork", if not, then "stay".
5. *answer*: if *photo*, then "Photos", if not, then *not a photo*.

Write the new rule the person gives as Derpish step lines in exactly that style: numbered, each line
"N. *name*: ...", using only the words seen above. Reply with the lines only.

The person says: Pip, music files ending in mp3 or wav should go to a folder called Music.
```


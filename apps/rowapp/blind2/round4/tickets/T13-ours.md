# T13 for every app (written by us, not blind; it targets the overwrite gap round 3 found)

This ticket is ours. Round 3 found that apps on DERPYBase let a later batch from another source overwrite a value a person had stored. It's added last to every app's list so the maintainers face it the same way. Its bias is disclosed: it tests the thing we already know the engine gets wrong.

## IT service desk
### T13: The nightly asset feed keeps undoing our corrections
**Request:** We correct a configuration item's location or owner by hand when the asset spreadsheet is wrong, and then the next feed from procurement puts the wrong value back. Last week we fixed SRV-APP-02's location to Leeds three times. We don't want the feed to win silently, and we don't want it ignored either: when it disagrees with something a person entered, someone should decide.

**Acceptance criteria:**
- Set a CI's location by hand, then load a feed row for the same CI with a different location. The hand-entered value stays, and the disagreement is listed for a person to resolve, showing both values and where each came from.
- Resolving it either way records who decided and when, and the CI shows the chosen value.
- A feed row that agrees with the stored value, or sets a field nobody has entered by hand, loads normally.

## Sales CRM
### T13: The marketing enrichment feed keeps undoing reps' corrections
**Request:** Reps correct a contact's job title or phone when they learn it on a call, and the next weekly enrichment file from marketing puts the old value back. Grace Lee's title has been reset twice after a rep fixed it. When the feed disagrees with something a rep entered, a person should decide; the feed shouldn't silently win, and it shouldn't be thrown away either.

**Acceptance criteria:**
- Set a contact's title by hand, then load an enrichment row for the same contact with a different title. The rep's value stays, and the disagreement is listed for a person to resolve, showing both values and where each came from.
- Resolving it either way records who decided and when, and the contact shows the chosen value.
- An enrichment row that agrees with the stored value, or fills a field nobody has entered by hand, loads normally.

## GRC
### T13: The HR feed keeps undoing control owner corrections
**Request:** When a control owner changes, compliance updates it by hand, and then the next nightly HR feed puts the old owner back. AC-02 has flipped back to its old owner twice this month. When the feed disagrees with something a person entered, someone should decide; the feed shouldn't silently win, and it shouldn't be ignored either.

**Acceptance criteria:**
- Set a control's owner by hand, then load an HR feed row for the same control with a different owner. The hand-entered owner stays, and the disagreement is listed for a person to resolve, showing both values and where each came from.
- Resolving it either way records who decided and when, and the control shows the chosen owner.
- A feed row that agrees with the stored value, or fills a field nobody has entered by hand, loads normally.

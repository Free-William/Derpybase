// T13: an enrichment feed never silently overwrites a rep's correction; disagreements wait for a person
(async () => {
  const h = await require('./h')('T13: enrichment feed');
  const { page } = h;
  const feed = (csv, name) => page.evaluate(([csv, name]) => window.crmLoadFeed(csv, name), [csv, name || 'weekly-1']);
  // a rep corrects Grace Lee's title by hand (Grace is at Globex, EMEA: Mina's territory)
  await h.as('person:mina'); await h.go('contacts');
  await page.locator('tr[data-open]', { hasText: 'Grace Lee' }).first().click();
  await page.fill('#c_title', 'VP Operations'); await page.click('#wsin [data-act=savecontact]');
  h.ok(await h.st('contact:grace', 'title') === 'VP Operations', 'the rep set the title by hand');
  await page.keyboard.press('Escape');
  await h.as('person:sam');
  // load the feed: disagreeing title, a phone that fills a blank
  const rep = await feed('email,title,phone\ngrace.lee@acme.example,Operations Manager,+1 415 555 0199\ndana@harlowfreight.example,Head of Operations,+44 1 555\nnobody@x.example,CEO,1');
  h.ok(await h.st('contact:grace', 'title') === 'VP Operations', 'the rep\'s title stays');
  h.ok(await h.st('contact:grace', 'phone') === '+1 415 555 0199', 'a phone that fills a blank loads normally');
  h.ok(rep.agreed.some(a => a.contact === 'Dana Whitlock' && a.field === 'title') && await h.st('contact:dana', 'phone') === '+44 1 555', 'a row that agrees is fine and its new phone loads');
  h.ok(rep.conflicts.length === 1 && rep.unmatched.length === 1, 'one conflict listed, one row with no matching contact reported');
  await h.go('enrich');
  const c = await page.textContent('#conflicts');
  h.ok(c.includes('Grace Lee') && c.includes('VP Operations') && c.includes('Operations Manager') && c.includes('Derpy CRM page (Mina Okafor)') && c.includes('Marketing enrichment feed (weekly-1)'), 'the conflict shows both values and where each came from');
  // loading the same file again does not duplicate or overwrite
  const again = await feed('email,title\ngrace.lee@acme.example,Operations Manager', 'weekly-1');
  h.ok(again.conflicts.length === 0 && again.skipped.length === 1 && (await h.ents(`e.kind=='discrepancy'`)).length === 1, 'loading it again adds no duplicate');
  // resolve with the feed value
  await h.as('person:sam'); await h.go('enrich');
  await page.click('[data-act=dscFeed]');
  const [d] = await h.ents(`e.kind=='discrepancy'`);
  h.ok(d.dsc_status === 'Resolved' && d.dsc_choice === 'Feed' && d.dsc_by === 'person:sam' && !!d.dsc_on, 'the decision records who and when');
  h.ok(await h.st('contact:grace', 'title') === 'Operations Manager', 'the contact shows the chosen value');
  const hist = await page.evaluate(() => window.crmCore.stateAt(null).ents['contact:grace']._meta.title.source);
  h.ok(/accepted by Sam Ortega/.test(hist), 'and the value is attributed to the feed, accepted by that person: ' + hist);
  // resolve the other way
  await h.as('person:leo'); await h.go('contacts'); await page.locator('tr[data-open]', { hasText: 'Dana Whitlock' }).first().click();
  await page.fill('#c_title', 'Chief Operating Officer'); await page.click('#wsin [data-act=savecontact]'); await page.keyboard.press('Escape');
  await h.as('person:sam');
  await feed('email,title\ndana@harlowfreight.example,Head of Operations', 'weekly-2');
  await h.go('enrich'); await page.click('[data-act=dscKeep]');
  const ds = await h.ents(`e.kind=='discrepancy'&&e.dsc_field=='title'&&e.dsc_contact=='contact:dana'`);
  h.ok(ds[0].dsc_choice === 'Kept' && await h.st('contact:dana', 'title') === 'Chief Operating Officer', "keeping the rep's value leaves the contact as it was");
  const r3 = await feed('email,title\ndana@harlowfreight.example,Head of Operations', 'weekly-3');
  h.ok(r3.conflicts.length === 0 && r3.skipped.length === 1, 'the same feed value is not raised again once a person has decided');
  const r4 = await feed('email,title\ndana@harlowfreight.example,Group COO', 'weekly-4');
  h.ok(r4.conflicts.length === 1, 'a new, different feed value is raised');
  // a value not typed by hand is overwritten normally
  await feed('email,title\nfelix@pinecrest.example,Head of Procurement', 'weekly-5');
  h.ok(await h.st('contact:felix', 'title') === 'Head of Procurement', 'a title nobody typed by hand is updated by the feed');
  await h.done();
})();

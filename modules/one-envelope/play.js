// SPDX-License-Identifier: Apache-2.0
const puzzle = dailyPuzzle(new Date());
const day = document.querySelector("#day");
const clues = document.querySelector("#clues");
const envelopes = document.querySelector("#envelopes");
const open = document.querySelector("#open");
const sound = document.querySelector("#sound");
const selection = document.querySelector("#selection");
const result = document.querySelector("#result");
const labels = ["A", "B", "C", "D"];

function read(key) {
  try { return localStorage.getItem(key); }
  catch { return null; }
}

function save(key, value) {
  try { localStorage.setItem(key, value); }
  catch { /* The puzzle also works without browser storage. */ }
}

function add(parent, tag, text) {
  const node = document.createElement(tag);
  node.textContent = text;
  parent.append(node);
  return node;
}

const soundKey = "one-envelope:sound";
let audio;
let audible = read(soundKey) === "on";

function updateSound() {
  sound.setAttribute("aria-pressed", String(audible));
  sound.textContent = audible ? "Sound on" : "Sound off";
}

function chime(frequency) {
  if (!audible || !window.AudioContext) return;
  try {
    audio ??= new AudioContext();
    void audio.resume().catch(() => {});
    const tone = audio.createOscillator();
    const volume = audio.createGain();
    tone.frequency.value = frequency;
    volume.gain.setValueAtTime(.06, audio.currentTime);
    volume.gain.exponentialRampToValueAtTime(.001, audio.currentTime + .15);
    tone.connect(volume).connect(audio.destination);
    tone.start();
    tone.stop(audio.currentTime + .16);
  } catch { /* Audio availability never affects puzzle state. */ }
}

sound.addEventListener("click", () => {
  audible = !audible;
  save(soundKey, audible ? "on" : "off");
  updateSound();
  chime(520);
});
updateSound();

day.dateTime = puzzle.key;
day.textContent = `${puzzle.key} UTC`;
puzzle.rules.forEach(rule => add(clues, "li", rule.text));

const cards = puzzle.envelopes.map((envelope, index) => {
  const card = add(envelopes, "label", "");
  const input = add(card, "input", "");
  input.type = "radio";
  input.name = "envelope";
  input.value = String(index);
  add(card, "strong", `Envelope ${labels[index]}`);
  const details = add(card, "dl", "");
  ["Route", "Stamp", "Serial"].forEach((key, attribute) => {
    add(details, "dt", key);
    add(details, "dd", envelope[attribute]);
  });
  return { card, input };
});

const answer = puzzle.envelopes.findIndex(envelope => puzzle.rules.every(rule => rule.test(envelope)));
const playKey = `one-envelope:answer:${puzzle.key}`;

function reveal(choice, fresh) {
  cards[choice].input.checked = true;
  cards[answer].card.dataset.answer = "";
  selection.disabled = true;
  open.disabled = true;
  open.textContent = "Envelope opened";
  const correct = choice === answer;
  add(result, "strong", correct ? `Dispatch accepted. Envelope ${labels[choice]} matches all three clues.`
    : `Dispatch declined. Envelope ${labels[answer]} matches all three clues.`);
  if (!correct) {
    const missed = puzzle.rules.filter(rule => !rule.test(puzzle.envelopes[choice]));
    add(result, "p", `Clues that envelope ${labels[choice]} missed:`);
    const mistakes = add(result, "ul", "");
    missed.forEach(rule => add(mistakes, "li", rule.text));
  }
  add(result, "p", "A new dispatch arrives at midnight UTC.");
  if (fresh) chime(correct ? 660 : 330);
}

const previous = read(playKey);
if (previous !== null && /^[0-3]$/.test(previous)) reveal(Number(previous), false);

selection.addEventListener("change", () => { open.disabled = false; });
document.querySelector("form").addEventListener("submit", event => {
  event.preventDefault();
  if (selection.disabled) return;
  if (new Date().toISOString().slice(0, 10) !== puzzle.key) {
    location.reload();
    return;
  }
  const choice = cards.findIndex(({ input }) => input.checked);
  if (choice === -1) return;
  save(playKey, String(choice));
  reveal(choice, true);
});

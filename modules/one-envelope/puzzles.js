// SPDX-License-Identifier: Apache-2.0
// Each case lists the dispatch route, stamp, and inclusive serial interval.
const cases = [
  { route: "Orchard", stamp: "Pear", low: 40, high: 49, envelopes: [
    ["Orchard", "Pear", 43], ["Workshop", "Pear", 47], ["Orchard", "Moon", 45], ["Orchard", "Pear", 54],
  ] },
  { route: "Lantern", stamp: "Moon", low: 60, high: 69, envelopes: [
    ["Lantern", "Moon", 69], ["Lantern", "Moon", 70], ["Lantern", "Key", 64], ["Kite", "Moon", 61],
  ] },
  { route: "Kite", stamp: "Feather", low: 10, high: 19, envelopes: [
    ["Kite", "Feather", 10], ["Green", "Feather", 13], ["Kite", "Feather", 9], ["Kite", "Bell", 12],
  ] },
  { route: "Workshop", stamp: "Key", low: 20, high: 29, envelopes: [
    ["Workshop", "Key", 27], ["Workshop", "Pear", 21], ["Hearth", "Key", 28], ["Workshop", "Key", 19],
  ] },
  { route: "Green", stamp: "Leaf", low: 50, high: 59, envelopes: [
    ["Green", "Leaf", 52], ["Green", "Leaf", 60], ["Green", "Bell", 55], ["Lantern", "Leaf", 58],
  ] },
  { route: "Hearth", stamp: "Bell", low: 30, high: 39, envelopes: [
    ["Hearth", "Bell", 34], ["Hearth", "Feather", 38], ["Hearth", "Bell", 29], ["Orchard", "Bell", 32],
  ] },
  { route: "Kite", stamp: "Moon", low: 70, high: 79, envelopes: [
    ["Kite", "Moon", 76], ["Green", "Moon", 74], ["Kite", "Pear", 70], ["Kite", "Moon", 68],
  ] },
];

function requirements(puzzle) {
  return [
    { text: `Addressed to ${puzzle.route}.`, test: ([route]) => route === puzzle.route },
    { text: `Sealed with the ${puzzle.stamp.toLowerCase()} stamp.`, test: ([, stamp]) => stamp === puzzle.stamp },
    { text: `Serial between ${puzzle.low} and ${puzzle.high}, inclusive.`,
      test: ([, , serial]) => serial >= puzzle.low && serial <= puzzle.high },
  ];
}

function dailyPuzzle(date) {
  // Reduce modulo the corpus length and rotate positions on a separate cycle.
  const day = Math.floor(date.getTime() / 86_400_000);
  const mod = (value, size) => ((value % size) + size) % size;
  const puzzle = cases[mod(day, cases.length)];
  const rotation = mod(day, puzzle.envelopes.length);
  const envelopes = puzzle.envelopes.slice(rotation).concat(puzzle.envelopes.slice(0, rotation));
  return { key: date.toISOString().slice(0, 10), envelopes, rules: requirements(puzzle) };
}

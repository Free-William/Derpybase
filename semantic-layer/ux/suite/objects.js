/* One live view over a row. A step follows one named connection, never a whole
   graph. Read the current projection each time (imports and role changes replace it). */
(function () {
  'use strict';
  const rows = window.SUITE_ROWS;
  const dictionary = new Map(rows.schema.map(rule => [rule.id, rule]));
  function object(kind, value) {
    const schema = dictionary.get(kind);
    if (!schema) throw Error('Unknown suite object ' + kind);
    function values(role) {
      const [target, local, foreign, format] = schema.links[role];
      if (!foreign) return value[local] || [];
      const candidates = rows[target] || [];
      if (!format && !local.includes(' ')) {
        const id = value[local];
        return id == null || id === '' ? [] : candidates.filter(row => row[foreign] === id);
      }
      const keys = foreign.split(' ');
      const wanted = local.split(' ').map((name, i) => {
        const v = value[name];
        if (i === keys.length - 1 && v != null) {
          if (format === 'slots') return Object.values(v).flatMap(x => String(x).split(','));
          if (format === 'list') return v.split('|');
          if (format === 'array') return v;
        }
        return [v];
      });
      return candidates.filter(row => keys.every((k, i) =>
        row[k] != null && row[k] !== '' && wanted[i].includes(row[k])));
    }
    return { kind, value, schema, values,
      follow: role => values(role).map(child => object(schema.links[role][0], child)),
      // Local edit key inside the owning dataset. Keep existing saved edits readable.
      key: () => schema.key ? schema.key.split(' ').map(k => value[k]).join('\u0001') : null
    };
  }
  window.SUITE_OBJECT = object;
})();

(() => {
  'use strict';
  const byId = id => document.getElementById(id);
  const rows = [...byId('species').querySelectorAll('label')];
  const ticks = rows.map(row => row.querySelector('input'));
  const name = byId('birdname');
  const area = byId('area');
  const missing = byId('missing');
  const notice = byId('notice');
  const normalize = value => value.toLowerCase().replace(/[^a-z0-9]/g, '');
  const names = rows.map(row => normalize(row.querySelector('strong').textContent));
  // Stable menu positions 1–60 are stored as 15 hex digits, four entries per digit.
  const signature = hex => [...hex].reduce((sum, digit) =>
    (sum * 17 + parseInt(digit, 16)) % 251, 0).toString(16).padStart(2, '0');
  function refresh() {
    const term = normalize(name.value);
    let shown = 0;
    rows.forEach((row, i) => {
      row.hidden = (area.value && row.dataset.area !== area.value) ||
        (missing.checked && ticks[i].checked) || !names[i].includes(term);
      if (!row.hidden) shown++;
    });
    const done = ticks.filter(box => box.checked).length;
    byId('birdtotal').textContent = done + ' / 60 studied';
    byId('birdcount').textContent = done + ' / 60 studied · ' + (60 - done) +
      ' remaining · ' + shown + ' shown';
    const bits = ticks.map(box => box.checked ? '1' : '0').join('');
    const hex = bits.match(/.{4}/g).map(group => parseInt(group, 2).toString(16)).join('');
    byId('code').value = 'B1-' + hex + '-' + signature(hex);
    byId('clearbirds').disabled = done === 0;
  }
  function showAll() {
    name.value = area.value = '';
    missing.checked = false;
    refresh();
  }
  byId('showall').addEventListener('click', showAll);
  byId('code').addEventListener('click', e => e.target.select());
  byId('restore').addEventListener('click', () => {
    const match = /^b1-([a-f0-9]{15})-([a-f0-9]{2})$/.exec(byId('saved').value.trim().toLowerCase());
    if (!match || signature(match[1]) !== match[2]) {
      notice.textContent = 'Check the code. Your current ticks are unchanged.';
      return;
    }
    if (ticks.some(t => t.checked) && !window.confirm('Replace all current ticks with the saved list?')) return;
    const bits = [...match[1]].map(h => parseInt(h, 16).toString(2).padStart(4, '0')).join('');
    ticks.forEach((box, i) => { box.checked = bits[i] === '1'; });
    showAll();
    notice.textContent = 'Saved list restored.';
  });
  byId('clearbirds').addEventListener('click', () => {
    if (!window.confirm('Clear every bird tick, including hidden ones?')) return;
    ticks.forEach(box => { box.checked = false; });
    showAll();
    notice.textContent = 'All ticks cleared.';
  });
  byId('species').addEventListener('change', e => {
    notice.textContent = '';
    const index = ticks.indexOf(e.target);
    refresh();
    if (index >= 0 && rows[index].hidden) {
      const next = ticks.find((box, i) => i > index && !rows[i].hidden);
      (next || byId('showall')).focus({preventScroll:true});
    }
  });
  name.addEventListener('input', refresh);
  area.addEventListener('change', refresh);
  missing.addEventListener('change', refresh);
  window.addEventListener('pageshow', refresh);
  refresh();
  byId('bird-controls').hidden = false;
  byId('birdbar').hidden = false;
})();

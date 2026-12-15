(() => {
  'use strict';
  const form = document.querySelector('.search');
  const box = form.querySelector('input');
  const grid = document.getElementById('grid');
  const params = () => new URLSearchParams(location.hash.slice(1));
  form.hidden = false;
  if (!grid) {
    form.addEventListener('submit', event => {
      event.preventDefault();
      const query = box.value.trim();
      location.assign('/all-articles.html' + (query ? '#' + new URLSearchParams({q:query}) : ''));
    });
    return;
  }
  const filters = document.querySelector('.filters');
  const menu = document.getElementById('topic');
  const status = document.getElementById('status');
  const normalize = value => value.toLowerCase().normalize('NFD')
    .replace(/[\u0300-\u036f’']/g, '').replace(/\bgta\s*(vi|6)\b/g, 'gta6')
    .replace(/[^a-z0-9]+/g, ' ').trim();
  const cards = Array.from(grid.querySelectorAll('.card'), card => {
    const link = card.querySelector('a');
    return {card, section:card.dataset.section, words:normalize(card.textContent + ' ' +
      link.pathname.split('/').pop().replace(/\.html$/, '') + ' ' + link.textContent +
      ' ' + card.querySelector('p').textContent)};
  });
  const topics = [...new Set(cards.map(row => row.section))].sort();
  for (const topic of topics) menu.add(new Option(topic, topic));
  function display(write) {
    const query = box.value.trim();
    const tokens = normalize(query).split(' ').filter(token => token && token !== 'gta6' && token !== 'gta');
    let shown = 0;
    for (const {card, section, words} of cards) {
      card.hidden = Boolean(menu.value && section !== menu.value) ||
        !tokens.every(token => words.includes(token));
      if (!card.hidden) shown++;
    }
    status.textContent = shown ? shown + ' of ' + cards.length + ' guides' : 'No matches. Try fewer words or clear the filters.';
    if (write) {
      const current = new URLSearchParams();
      if (query) current.set('q',query);
      if (menu.value) current.set('topic',menu.value);
      history.replaceState(null, '', location.pathname + location.search + (current.toString() ? '#' + current : ''));
    }
  }
  function restore() {
    const p = params();
    menu.value = topics.includes(p.get('topic')) ? p.get('topic') : '';
    box.value = (p.get('q') || '').slice(0,100);
    display(false);
  }
  box.addEventListener('input', () => display(true));
  menu.addEventListener('change', () => display(true));
  form.addEventListener('submit', event => {
    event.preventDefault();
    display(true);
    const first = grid.querySelector('.card:not([hidden]) a');
    if (first) first.focus();
  });
  document.getElementById('reset').addEventListener('click', () => {
    box.value = menu.value = '';
    display(true);
    box.focus();
  });
  window.addEventListener('hashchange', restore);
  window.addEventListener('pageshow', restore);
  filters.hidden = false;
  restore();
})();

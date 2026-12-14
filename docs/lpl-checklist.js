(() => {
  'use strict';
  const ticks = Array.from(document.querySelectorAll('#route input'));
  const count = document.getElementById('count');
  const reset = document.getElementById('reset');
  const refresh = () => {
    const marked = ticks.filter(box => box.checked).length;
    const first = ticks.findIndex(box => !box.checked);
    const hint = first < 0 ? 'Check for the reactor text.' :
      first < marked ? 'Check the gap at stop ' + (first + 1) + '.' : 'Next stop ' + (first + 1);
    count.textContent = marked + ' / ' + ticks.length + ' · ' + hint;
    reset.disabled = !marked;
  };
  ticks.forEach(box => box.addEventListener('change', refresh));
  reset.addEventListener('click', () => {
    if (!window.confirm('Clear every tick on this checklist?')) return;
    ticks.forEach(box => { box.checked = false; });
    refresh();
    ticks[0].focus();
  });
  document.querySelector('.checkbar').hidden = false;
  window.addEventListener('pageshow', refresh);
  refresh();
})();

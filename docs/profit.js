(() => {
  'use strict';
  const tool = document.getElementById('profit');
  const runs = [...tool.querySelectorAll('fieldset')];
  const message = document.getElementById('comparison');
  const dollars = new Intl.NumberFormat('en-US', {style:'currency', currency:'USD'});
  function calculate(field) {
    const entries = [...field.querySelectorAll('input')];
    const [gross, costs, minutes] = entries.map(e => e.valueAsNumber);
    const output = field.querySelector('output');
    const net = gross - costs;
    const rate = net / minutes;
    if (entries.some(e => !e.validity.valid || !Number.isFinite(e.valueAsNumber)) ||
        !Number.isFinite(rate) || Math.abs(rate) > Number.MAX_SAFE_INTEGER / 100) {
      output.textContent = 'Use zero or more for money and at least 0.01 minutes.';
      return null;
    }
    output.textContent = dollars.format(net) + ' net · ' + dollars.format(rate) + ' per minute';
    return Math.round(rate * 100);
  }
  function compare() {
    const [a, b] = runs.map(calculate);
    message.textContent = a === null || b === null ? 'Check both runs to compare them.' :
      a === b ? 'Both runs have the same rate to the nearest cent.' :
      'Run ' + (a > b ? 'A' : 'B') + ' leads by ' + dollars.format(Math.abs(a - b) / 100) + ' per minute.';
  }
  document.getElementById('example').addEventListener('click', () => {
    tool.querySelectorAll('input').forEach(e => { e.value = e.defaultValue; });
    compare();
  });
  tool.addEventListener('input', compare);
  window.addEventListener('pageshow', compare);
  compare();
  tool.hidden = false;
})();

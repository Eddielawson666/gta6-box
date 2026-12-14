(() => {
  'use strict';
  const tool = document.getElementById('space');
  const needed = document.getElementById('needed');
  const free = document.getElementById('free');
  const output = document.getElementById('result');
  const update = () => {
    const total = needed.valueAsNumber;
    const have = free.valueAsNumber;
    if (!Number.isFinite(total) || total < 0.01 || !Number.isFinite(have) || have < 0) {
      output.textContent = 'Enter a positive requirement and your available GB (zero or more).';
      return;
    }
    const gap = total - have;
    const amount = Math.abs(gap).toLocaleString('en-US', {maximumFractionDigits:2});
    const label = amount === '0' ? 'less than 0.01' : amount;
    output.textContent = gap > 0 ? 'Free about ' + label + ' GB more on this drive.' :
      gap === 0 ? 'Exact fit for this requirement. No spare space.' :
      'You have ' + label + ' GB above the requirement.';
  };
  tool.hidden = false;
  tool.addEventListener('input', update);
  window.addEventListener('pageshow', update);
  update();
})();

const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const marker = html.indexOf('if (window.__erpCuttingsRestoreV2) return;');
assert.notEqual(marker, -1, 'cuttings initialization script must exist');
const script = html.slice(html.lastIndexOf('<script>', marker) + '<script>'.length, html.indexOf('</script>', marker));
const storageKey = 'erp_323studio_state';

function run(saved, state = {}) {
  let stored = saved === undefined ? null : JSON.stringify(saved);
  let writes = 0;
  const context = {
    window: { ERPState: state },
    localStorage: {
      getItem: (key) => key === storageKey ? stored : null,
      setItem: (key, value) => {
        assert.equal(key, storageKey);
        stored = value;
        writes++;
      },
    },
  };
  vm.runInNewContext(script, context);
  return { context, getStored: () => stored, getWrites: () => writes };
}

test('missing cutting data does not seed or write an empty state', () => {
  const result = run();
  assert.equal(result.getStored(), null);
  assert.equal(result.getWrites(), 0);
  assert.equal(result.context.window.ERPState.cuttings, undefined);
  assert.equal(result.context.window.ERPCuttingsRestoreV2.ensureCuttings().length, 0);
  assert.equal(result.context.window.ERPCuttingsRestoreV2.seed, undefined);
});

test('saved cuttings, including an empty array, are preserved', () => {
  for (const cuttings of [[], [{ id: 'existing' }]]) {
    const result = run({ cuttings });
    assert.equal(result.getWrites(), 0);
    assert.equal(JSON.stringify(result.context.window.ERPState.cuttings), JSON.stringify(cuttings));
  }
});

test('existing in-memory cuttings are persisted when storage has none', () => {
  const result = run({ other: 'keep' }, { cuttings: [{ id: 'existing' }] });
  assert.deepEqual(JSON.parse(result.getStored()), { other: 'keep', cuttings: [{ id: 'existing' }] });
  assert.equal(result.getWrites(), 1);
});

const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8').replace(/\r\n/g, '\n');
const start = html.indexOf("(() => {\n  const DEFAULT_PURCHASE_FILTER");
const end = html.indexOf("\n(() => {\n  if (window.__ERP_MULTI_APP_NAV_LOADED__)", start);
assert.ok(start !== -1 && end !== -1, 'production module must exist');
const script = html.slice(start, end);

function setup(data = {}, failingTable = '') {
  const calls = [];
  const handlers = {};
  const container = { innerHTML: '', querySelectorAll: () => [] };
  class Form {}
  const window = {
    ERPState: { activeRoute: 'purchase' },
    erpCurrentPermissions: {},
    addEventListener() {},
    erpSupabase: {
      from(table) {
        calls.push(table);
        return {
          select() { return this; },
          order() {
            return Promise.resolve(table === failingTable
              ? { error: { message: 'query failed' } }
              : { data: data[table] || [] });
          },
        };
      },
    },
  };
  const document = {
    getElementById: () => container,
    addEventListener(type, handler) { (handlers[type] ||= []).push(handler); },
  };
  vm.runInNewContext(script, {
    window, document, console: { error() {} }, HTMLFormElement: Form,
    FormData: class { get() { return ''; } }, Intl, Date, Map, Number, String,
    Promise, setTimeout, clearTimeout,
  });
  return {
    window, calls, container, Form,
    dispatch: (type, event) => handlers[type].forEach((handler) => handler(event)),
  };
}

test('warehouse loads only the required tables and calculates balances', async () => {
  const app = setup({
    production_supply_items: [{ id: 'a', name: 'Thread', unit: 'pcs' }],
    production_supply_movements: [
      { item_id: 'a', movement_type: 'IN', quantity: 7 },
      { item_id: 'a', movement_type: 'OUT', quantity: 3 },
    ],
  });
  app.window.ERPState.activeRoute = 'gudang-produksi';
  await app.window.renderProductionWarehouseView();
  assert.deepEqual(app.calls, [
    'production_supply_items', 'production_supply_movements', 'production_purchase_orders',
  ]);
  assert.match(app.container.innerHTML, />4<\/td>/);
  assert.match(app.container.innerHTML, /Thread/);
});

test('purchase tab and filters reuse loaded data, while refresh reloads it', async () => {
  const app = setup();
  await app.window.renderProductionPurchaseView();
  assert.equal(app.calls.length, 5);
  assert.ok(!app.calls.includes('production_supply_movements'));
  app.dispatch('click', { target: { closest: (selector) =>
    selector === '[data-purchase-tab]' ? { dataset: { purchaseTab: 'payments' } } : null,
  } });
  assert.equal(app.calls.length, 5);
  assert.match(app.container.innerHTML, /production-payment-form/);
  const form = new app.Form();
  form.id = 'production-purchase-filter';
  app.dispatch('submit', { target: form, preventDefault() {} });
  app.dispatch('click', { target: { closest: (selector) =>
    selector === '[data-purchase-clear-filter]' ? {} : null,
  } });
  assert.equal(app.calls.length, 5);
  app.dispatch('click', { target: { closest: (selector) =>
    selector === '[data-purchase-refresh]' ? {} : null,
  } });
  assert.equal(app.calls.length, 10);
});

test('required query failures remain visible', async () => {
  const app = setup({}, 'production_supply_items');
  app.window.ERPState.activeRoute = 'gudang-produksi';
  await app.window.renderProductionWarehouseView();
  assert.match(app.container.innerHTML, /query failed/);
});

test('opening Bahan Baku updates its stock without rerendering the previous dashboard', () => {
  const start = html.indexOf('  function syncBahanBakuToDashboard() {');
  const end = html.indexOf('  function refreshRollSummaryLive()', start);
  assert.ok(start !== -1 && end !== -1);
  const state = { activeRoute: 'bahan-baku', rawMaterials: [{ totalKg: 7 }, { kg: 3 }] };
  let dashboardRenders = 0;
  const context = {
    window: {
      ERPState: state,
      renderLeadTimeCarousel() { dashboardRenders++; },
      updateDashboardFromState() { dashboardRenders++; },
    },
    ensureBahanBakuState: () => state,
    toNum: Number,
  };
  vm.runInNewContext(html.slice(start, end) + '\nsyncBahanBakuToDashboard();', context);
  assert.equal(state.rawMaterialStock, 10);
  assert.equal(dashboardRenders, 0);
});

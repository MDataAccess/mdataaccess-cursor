import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';

const workflow = JSON.parse(readFileSync(new URL('./n8n-ecb-release-watch.json', import.meta.url)));
const byName = Object.fromEntries(workflow.nodes.map(node => [node.name, node]));
const compile = name => new Function('$input', '$execution', '$getWorkflowStaticData', '$', byName[name].parameters.jsCode);
const select = compile('Select new ECB release');
const report = compile('Report quote');
const item = (id, isoDate = '2025-10-29T10:00:00Z') => ({ json: {
  title: id, isoDate, link: 'https://www.ecb.europa.eu/press/pr/date/2025/html/ecb.' + id + '.en.html',
} });
const latest = item('pr2', '2025-10-30T10:00:00Z');
function choose(items, state, mode = 'production', scheduled = mode === 'production') {
  return select({ all: () => items }, { mode }, () => state, name => { assert.equal(name, 'Every six hours'); return { isExecuted: scheduled }; });
}
function finish(json, selected, state, mode = 'production', scheduled = mode === 'production') {
  return report({ first: () => ({ json }) }, { mode }, () => state, name => {
    if (name === 'Every six hours') return { isExecuted: scheduled };
    assert.equal(name, 'Select new ECB release');
    return { first: () => selected };
  });
}
test('imports inactive, sends one unsigned fixed-origin GET with redirects disabled', () => {
  assert.equal(workflow.active, false);
  assert.equal(workflow.nodes.filter(n => n.type === 'n8n-nodes-base.httpRequest').length, 1);
  for (const node of workflow.nodes) assert.equal(node.credentials, undefined);
  const p = byName['Get unsigned MDataAccess quote'].parameters;
  assert.equal(p.method, 'GET');
  assert.equal(p.url, 'https://api.mdataaccess.com/read');
  assert.equal(p.authentication, 'none');
  assert.equal(p.options.redirect.redirect.followRedirects, false);
  assert.equal(p.sendHeaders, undefined);
});
test('ignores unrelated links, alternate domains and invalid dates', () => {
  const bad = item('pr3', '2025-10-31T10:00:00Z');
  bad.json.link = bad.json.link.replace('www.ecb.europa.eu', 'www.ecb.europa.eu.example.com');
  const u = item('pr4');
  u.json.link += '?private=value';
  const result = choose([bad, u, item('pr5', 'not a date'), item('pr1'), latest], {}, 'test');
  assert.equal(result[0].json.sourceUrl, latest.json.link);
  assert.deepEqual(choose([bad, u], {}, 'test'), []);
});
test('first scheduled run seeds; unchanged or older releases do not request quotes', () => {
  const state = {};
  assert.deepEqual(choose([latest], state), []);
  assert.equal(state.ecbReleaseCheckpoint.sourceUrl, latest.json.link);
  assert.deepEqual(choose([latest, item('pr1')], state), []);
  assert.deepEqual(choose([item('pr1')], state), []);
});
test('only a valid unsigned quote advances the production checkpoint', () => {
  const state = {};
  choose([item('pr1')], state);
  const [selected] = choose([latest], state);
  assert.equal(selected.json.sourceUrl, latest.json.link);
  assert.throws(() => finish({ statusCode: 402, headers: {} }, selected, state));
  assert.throws(() => finish({ statusCode: 503, headers: { 'payment-required': 'fixture' } }, selected, state));
  assert.match(state.ecbReleaseCheckpoint.sourceUrl, /pr1/);
  const result = finish({ statusCode: 402, headers: { 'PAYMENT-REQUIRED': 'fixture' } }, selected, state);
  assert.equal(result[0].json.status, 'unpaid_quote_only');
  assert.deepEqual(choose([latest], state), []);
});
test('manual preview never changes the production state', () => {
  const state = {};
  const [selected] = choose([latest], state, 'test');
  finish({ statusCode: 402, headers: { 'payment-required': 'fixture' } }, selected, state, 'test');
  assert.deepEqual(state, {});
});

test('normalizes the official feed double slash variant', () => {
  const mixed = { json: { ...latest.json, link: latest.json.link.replace('.eu/press', '.eu//press') } };
  assert.equal(choose([mixed], {}, 'test')[0].json.sourceUrl, latest.json.link);
});

test('a CLI manual trigger previews even when n8n classifies mode as production', () => {
  const state = {};
  const [s] = choose([latest], state, 'production', false);
  assert.equal(finish({ statusCode: 402, headers: { 'payment-required': 'fixture' } }, s, state, 'production', false)[0].json.status, 'unpaid_quote_only');
  assert.deepEqual(state, {});
});

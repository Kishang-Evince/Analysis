import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { buildInstructions, RULES_FILE } from './brief-builder-text.mjs';

const rules = () => readFileSync(new URL(RULES_FILE, import.meta.url), 'utf8');
test('text is short and complete', () => {
  const n = buildInstructions().length;
  assert.ok(n >= 3000 && n <= 9000, `text is ${n} characters`);
});

test('the built text is the rules file and nothing else', () => {
  assert.equal(buildInstructions(), rules().trimEnd() + '\n');
});

test('rules hold no fragment, class name or tile rule any more', () => {
  const r = rules();
  assert.ok(!/fragment|FRAGMENTS|@@|<table|class=|KPI|tile/i.test(r));
});

test('no em dash, no semicolon, no double brace, no @@', () => {
  assert.ok(!/[—;]|\{\{|\}\}|@@/.test(buildInstructions()));
});

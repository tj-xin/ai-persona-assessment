import assert from 'node:assert/strict';
import test from 'node:test';
import { buildAxes } from '../app/assessment/result/axes.ts';
import { personaContent } from '../app/assessment/result/persona-content.ts';

test('maps all research codes to the approved display codes and names', () => {
  assert.deepEqual(Object.entries(personaContent).map(([key, { code, name }]) => [key, code, name]), [
    ['HHH', 'AVC', '理性掌舵者'], ['HHL', 'AVF', '求证探索者'], ['HLH', 'AOC', '审慎协作者'],
    ['HLL', 'AOF', '灵感驱动者'], ['LHH', 'RVC', '独立观察者'], ['LHL', 'RVF', '事实追寻者'],
    ['LLH', 'ROC', '边界守护者'], ['LLL', 'ROF', '轻量体验者'],
  ]);
  assert.equal(new Set(Object.values(personaContent).map(({ visual }) => JSON.stringify(visual))).size, 8);
  for (const { subtitle, profile, strengths, scenarios, advice, quote } of Object.values(personaContent)) {
    for (const text of [subtitle, ...profile, ...strengths, ...scenarios, ...advice, quote]) {
      assert.ok(text.trim().length > 10);
    }
    assert.ok(profile.length >= 2 && strengths.length >= 2 && advice.length >= 2);
    assert.ok(scenarios.length >= 1);
  }
});

test('keeps exact left, middle, right and intermediate axis positions', () => {
  assert.deepEqual(buildAxes([1, 3, 5]).map(({ offset }) => offset), [-1, 0, 1]);
  assert.deepEqual(buildAxes([2.875, 3.125, 4]).map(({ offset }) => offset), [-0.0625, 0.0625, 0.5]);
});

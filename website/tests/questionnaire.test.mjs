import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { readQuestionnaire } from './read-questionnaire.mjs';

const bank = JSON.parse(readFileSync(new URL('../data/questionnaire.json', import.meta.url), 'utf8'));

test('public bank matches frozen V1.2 text and excludes the answer key', () => {
  assert.deepEqual(bank, readQuestionnaire());
  assert.deepEqual(bank.questions.map(({ id }) => id),
    Array.from({ length: 29 }, (_, index) => 'Q' + String(index + 1).padStart(2, '0')));
  assert.equal(bank.questions.filter(({ kind }) => kind === 'scale').length, 24);
  for (const question of bank.questions.slice(24)) {
    assert.equal(question.options.map(({ key }) => key).join(''), 'ABCD');
  }
  assert.equal(bank.scale.length, 5);
  assert.match(bank.completionInstruction, /完成全部29道题/);
  assert.doesNotMatch(JSON.stringify(bank), /不适用/);
});

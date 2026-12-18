import assert from 'node:assert/strict';
import test from 'node:test';
import { InvalidAnswersError, scoreAssessment, scoreSubmission } from '../app/scoring.ts';

function fixture(dimensions = [3, 3, 3], situations = ['B', 'A', 'B', 'D', 'D']) {
  const scale = dimensions.flatMap((value) => Array(8).fill(value));
  return Object.fromEntries([...scale, ...situations].map((value, index) =>
    ['Q' + String(index + 1).padStart(2, '0'), value]));
}

for (const [code, name] of Object.entries({
  HHH: '理性掌舵者', HHL: '深度探索者', HLH: '稳健创造者', HLL: '灵感驱动者',
  LHH: '审慎观察者', LHL: '独立思考者', LLH: '边界守护者', LLL: '随性体验者',
})) {
  test(`maps ${code} to ${name}`, () => {
    const result = scoreSubmission(fixture([...code].map((letter) => letter === 'H' ? 4 : 3)));
    assert.equal(result.personaCode, code);
    assert.equal(result.personaName, name);
  });
}

test('keeps exact means and assigns the exact midpoint to L', () => {
  const input = { ...fixture(), Q01: 4, Q17: 2 };
  const result = scoreSubmission(input);
  assert.deepEqual(result.dimensions, { d1: 3.125, d2: 3, d3: 2.875 });
  assert.equal(result.personaCode, 'HLL');
  assert.deepEqual(result.answers, input);
  assert.equal(result.questionnaireVersion, 'V1.2');
  assert.equal(result.scoringVersion, '1.0.0');
});

test('rejects missing, out-of-range, noninteger, null and illegal SJT answers', () => {
  const missing = fixture();
  delete missing.Q08;
  const substituted = { ...missing, Q30: 4 };
  for (const answers of [
    missing, substituted, null, [], { ...fixture(), personaCode: 'HHH' },
    ...[0, 6, 3.5, '3', null, undefined, true].map((value) => ({ ...fixture(), Q01: value })),
    ...['E', 'b', 1, null].map((value) => ({ ...fixture(), Q25: value })),
  ]) {
    assert.throws(() => scoreSubmission(answers), InvalidAnswersError);
  }
});

test('scores each SJT answer and leaves Persona independent of SJT', () => {
  const correct = scoreSubmission(fixture());
  const mixed = scoreSubmission(fixture(undefined, ['B', 'C', 'B', 'A', 'D']));
  const wrong = scoreSubmission(fixture(undefined, ['A', 'B', 'A', 'B', 'B']));
  assert.deepEqual(correct.situationScores, { Q25: 1, Q26: 1, Q27: 1, Q28: 1, Q29: 1 });
  assert.deepEqual(mixed.situationScores, { Q25: 1, Q26: 0, Q27: 1, Q28: 0, Q29: 1 });
  assert.deepEqual([correct.situationTotal, mixed.situationTotal, wrong.situationTotal], [5, 3, 0]);
  assert.equal(correct.personaCode, mixed.personaCode);
  assert.equal(correct.personaCode, wrong.personaCode);
});

test('AC01 only affects the attention flag', () => {
  for (const AC01 of [1, 2, 3, 4, 5]) {
    const result = scoreAssessment({ ...fixture(), AC01 });
    assert.equal(result.attentionPassed, AC01 === 3);
    assert.equal(result.personaCode, 'LLL');
    assert.deepEqual(result.dimensions, { d1: 3, d2: 3, d3: 3 });
    assert.equal(result.situationTotal, 5);
  }
});

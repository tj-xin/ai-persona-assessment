import bank from '../data/questionnaire.json' with { type: 'json' };

export const SCORING_VERSION = '1.0.0';

const personaNames = {
  HHH: '理性掌舵者',
  HHL: '深度探索者',
  HLH: '稳健创造者',
  HLL: '灵感驱动者',
  LHH: '审慎观察者',
  LHL: '独立思考者',
  LLH: '边界守护者',
  LLL: '随性体验者',
} as const;

const situationAnswerKey = ['B', 'A', 'B', 'D', 'D'] as const;
type SituationAnswer = 'A' | 'B' | 'C' | 'D';
type Side = 'H' | 'L';
type PersonaCode = `${Side}${Side}${Side}`;

export class InvalidAnswersError extends Error {}

function isSituationAnswer(value: unknown): value is SituationAnswer {
  return value === 'A' || value === 'B' || value === 'C' || value === 'D';
}

function average(scores: number[]) {
  return scores.reduce((sum, score) => sum + score, 0) / scores.length;
}

function side(score: number): Side {
  return score > 3 ? 'H' : 'L';
}

export function scoreSubmission(input: unknown) {
  if (!input || typeof input !== 'object' || Array.isArray(input)) {
    throw new InvalidAnswersError('答案必须按题号提交。');
  }
  if (Object.keys(input).length !== bank.questions.length) {
    throw new InvalidAnswersError('请提交全部 29 道题的答案。');
  }

  const submitted = input as Record<string, unknown>;
  const answers: Record<string, number | SituationAnswer> = {};
  const scale: number[] = [];
  const situationScores: Record<string, 0 | 1> = {};
  let situationIndex = 0;

  for (const question of bank.questions) {
    const value = Object.hasOwn(submitted, question.id) ? submitted[question.id] : undefined;
    if (question.kind === 'scale') {
      if (typeof value !== 'number' || !Number.isInteger(value) || value < 1 || value > 5) {
        throw new InvalidAnswersError(`${question.id} 必须选择 1–5 的整数选项。`);
      }
      scale.push(value);
      answers[question.id] = value;
    } else {
      if (!isSituationAnswer(value)) {
        throw new InvalidAnswersError(`${question.id} 必须选择 A、B、C 或 D。`);
      }
      answers[question.id] = value;
      situationScores[question.id] = value === situationAnswerKey[situationIndex] ? 1 : 0;
      situationIndex++;
    }
  }

  const d1 = average(scale.slice(0, 8));
  const d2 = average(scale.slice(8, 16));
  const d3 = average(scale.slice(16, 24));
  const personaCode: PersonaCode = `${side(d1)}${side(d2)}${side(d3)}`;

  return {
    answers,
    dimensions: { d1, d2, d3 },
    situationScores,
    situationTotal: Object.values(situationScores).reduce<number>((sum, score) => sum + score, 0),
    personaCode,
    personaName: personaNames[personaCode],
    questionnaireVersion: bank.version,
    scoringVersion: SCORING_VERSION,
  };
}

export function scoreAssessment({ AC01, ...answers }: Record<string, unknown>) {
  if (typeof AC01 !== 'number' || !Number.isInteger(AC01) || AC01 < 1 || AC01 > 5) {
    throw new InvalidAnswersError('AC01 必须选择 1–5 的整数选项。');
  }
  const { dimensions, personaCode, situationTotal, situationScores } = scoreSubmission(answers);
  return { dimensions, personaCode, situationTotal, situationScores, attentionPassed: AC01 === 3 };
}

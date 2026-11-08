import { createHash, timingSafeEqual } from 'node:crypto';
import type { Pool } from 'pg';
import bank from '../data/questionnaire.json' with { type: 'json' };
import type { Source } from './collection.ts';

const questionIds = bank.questions.map(({ id }) => id);
const situationIds = questionIds.slice(24);
const columns = [
  'id', ...questionIds, 'D1', 'D2', 'D3', ...situationIds.map((id) => id + '_score'),
  'SJT_total', 'persona_code', 'persona_name', 'questionnaire_version', 'scoring_version',
  'submitted_at', 'data_source', 'submission_status', 'quality_status', 'consent_version', 'consent_at',
];

function csvField(value: string | number) {
  return '"' + String(value).replaceAll('"', '""') + '"';
}

export function matchesSecret(supplied: string, expected: string | undefined) {
  const digest = (value: string) => createHash('sha256').update(value).digest();
  return Boolean(expected && expected.length >= 32 && timingSafeEqual(digest(supplied), digest(expected)));
}

export async function exportResponse(request: Request, token: string | undefined, connect: () => Pool, source: Source) {
  const supplied = request.headers.get('authorization') ?? '';
  const headers = { 'Cache-Control': 'no-store' };
  if (!token || !matchesSecret(supplied.startsWith('Bearer ') ? supplied.slice(7) : '', token)) {
    return new Response(null, { status: 401, headers: { ...headers, 'WWW-Authenticate': 'Bearer' } });
  }
  try {
    const { rows } = await connect().query(`
      SELECT id, answers, d1, d2, d3, sjt_scores, sjt_total, persona_code, persona_name,
             questionnaire_version, scoring_version, submitted_at, data_source, submission_status, quality_status,
             consent_version, consent_at
        FROM submissions WHERE submission_status = 'complete' AND data_source = $1
       ORDER BY submitted_at, id`, [source]);
    const lines = rows.map((row) => [
      row.id, ...questionIds.map((id) => row.answers[id]), row.d1, row.d2, row.d3,
      ...situationIds.map((id) => row.sjt_scores[id]), row.sjt_total, row.persona_code, row.persona_name,
      row.questionnaire_version, row.scoring_version, row.submitted_at.toISOString(),
      row.data_source, row.submission_status, row.quality_status,
      row.consent_version ?? '', row.consent_at?.toISOString() ?? '',
    ].map(csvField).join(','));
    return new Response('\uFEFF' + [columns.join(','), ...lines].join('\r\n') + '\r\n', {
      headers: {
        ...headers,
        'Content-Type': 'text/csv; charset=utf-8',
        'Content-Disposition': 'attachment; filename="ai-persona-submissions.csv"',
      },
    });
  } catch {
    return new Response('导出暂不可用。', { status: 503, headers });
  }
}

import { randomUUID } from 'node:crypto';
import type { Pool } from 'pg';
import type { scoreSubmission } from './scoring.ts';
import type { Source } from './collection.ts';

export const resultCookie = 'ai_persona_result';
export const uuidPattern = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
type Scores = ReturnType<typeof scoreSubmission>;

export async function saveSubmission(pool: Pool, submissionKey: string, scored: Scores, source: Source, consentVersion: string) {
  const client = await pool.connect();
  let discard = false;
  try {
    await client.query('BEGIN ISOLATION LEVEL READ COMMITTED');
    const values = [
      randomUUID(), submissionKey, JSON.stringify(scored.answers),
      scored.dimensions.d1, scored.dimensions.d2, scored.dimensions.d3,
      JSON.stringify(scored.situationScores), scored.situationTotal, scored.personaCode,
      scored.personaName, scored.questionnaireVersion, scored.scoringVersion,
      source, consentVersion,
    ];
    const inserted = await client.query<{ id: string }>(
      `INSERT INTO submissions
         (id, submission_key, answers, d1, d2, d3, sjt_scores, sjt_total,
          persona_code, persona_name, questionnaire_version, scoring_version, data_source, consent_version, consent_at)
       VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, now())
       ON CONFLICT (submission_key) DO NOTHING RETURNING id`, values,
    );
    // A separate statement sees the winner of any concurrent insert under READ COMMITTED.
    const row = inserted.rows[0] ?? (await client.query<{ id: string }>(
      `SELECT id FROM submissions WHERE submission_key = $1 AND answers = $2::jsonb
         AND questionnaire_version = $3 AND data_source = $4 AND consent_version = $5`,
      [submissionKey, values[2], scored.questionnaireVersion, source, consentVersion],
    )).rows[0];
    await client.query('COMMIT');
    return row?.id ?? null;
  } catch (error) {
    try {
      await client.query('ROLLBACK');
    } catch {
      discard = true;
    }
    throw error;
  } finally {
    client.release(discard);
  }
}

import { readFile } from 'node:fs/promises';
import pg from 'pg';
import { database } from '../server/database.ts';

let pool;
try {
  pool = process.argv.includes('--research')
    ? new pg.Pool({ connectionString: process.env.AI_PERSONA_RESEARCH_MIGRATION_DATABASE_URL })
    : database();
  if (process.argv.includes('--research') && !process.env.AI_PERSONA_RESEARCH_MIGRATION_DATABASE_URL) {
    throw new Error('Migration database is not configured.');
  }
  const client = await pool.connect();
  try {
    await client.query('BEGIN');
    await client.query("SELECT pg_advisory_xact_lock(hashtext('ai_persona_migrations'))");
    await client.query('CREATE TABLE IF NOT EXISTS schema_migrations (version text PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now())');
    for (const version of ['001_submissions', '002_submission_consent']) {
      const { rowCount } = await client.query(
        'INSERT INTO schema_migrations (version) VALUES ($1) ON CONFLICT DO NOTHING', [version],
      );
      if (rowCount) await client.query(await readFile(new URL(`../db/${version}.sql`, import.meta.url), 'utf8'));
      console.log(rowCount ? `Applying ${version}.` : `${version} already applied.`);
    }
    await client.query('COMMIT');
    console.log('Migration transaction committed.');
  } catch (error) {
    await client.query('ROLLBACK');
    throw error;
  } finally {
    client.release();
  }
} catch (error) {
  console.error('Migration failed (' + (error.code ?? 'configuration') + '). Check DATABASE_URL and the local PostgreSQL service.');
  process.exitCode = 1;
} finally {
  await pool?.end();
}

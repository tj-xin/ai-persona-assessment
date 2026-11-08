import { readFile } from 'node:fs/promises';
import { database } from '../server/database.ts';

let pool;
try {
  pool = database();
  const client = await pool.connect();
  try {
    await client.query('BEGIN');
    await client.query("SELECT pg_advisory_xact_lock(hashtext('ai_persona_migrations'))");
    await client.query('CREATE TABLE IF NOT EXISTS schema_migrations (version text PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now())');
    const version = '001_submissions';
    const { rowCount } = await client.query(
      'INSERT INTO schema_migrations (version) VALUES ($1) ON CONFLICT DO NOTHING', [version],
    );
    if (rowCount) {
      await client.query(await readFile(new URL('../db/001_submissions.sql', import.meta.url), 'utf8'));
    }
    await client.query('COMMIT');
    console.log(rowCount ? `Applied ${version}.` : `${version} already applied.`);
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

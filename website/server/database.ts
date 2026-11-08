import pg from 'pg';

import type { Source } from './collection.ts';

const pools = new Map<string, pg.Pool>();

export function database(source: Source = 'local_test', access: 'application' | 'export' = 'application') {
  const name = source === 'local_test' ? 'DATABASE_URL' : access === 'export'
    ? 'AI_PERSONA_RESEARCH_EXPORT_DATABASE_URL' : 'AI_PERSONA_RESEARCH_DATABASE_URL';
  const connectionString = process.env[name];
  if (!connectionString || connectionString.includes('REPLACE_WITH_URL_ENCODED_PASSWORD')) {
    throw new Error('DATABASE_URL is not configured.');
  }
  if (source === 'local_test' && !['localhost', '127.0.0.1', '[::1]'].includes(new URL(connectionString).hostname)) {
    throw new Error('The local database must use loopback.');
  }
  const existing = pools.get(name);
  if (existing) return existing;
  const pool = new pg.Pool({
    connectionString,
    max: 5,
    connectionTimeoutMillis: 3000,
    statement_timeout: 10000,
    options: source === 'research' && access === 'export' ? '-c default_transaction_read_only=on' : undefined,
  });
  pool.on('error', () => console.error('ai_persona_database_idle_error'));
  pools.set(name, pool);
  return pool;
}

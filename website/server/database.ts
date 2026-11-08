import pg from 'pg';

let pool: pg.Pool | undefined;

export function database() {
  const connectionString = process.env.DATABASE_URL;
  if (!connectionString || connectionString.includes('REPLACE_WITH_URL_ENCODED_PASSWORD')) {
    throw new Error('DATABASE_URL is not configured.');
  }
  return pool ??= new pg.Pool({
    connectionString,
    max: 5,
    connectionTimeoutMillis: 3000,
    statement_timeout: 10000,
  });
}

export function localSubmissionsEnabled() {
  return process.env.NODE_ENV === 'development' && process.env.AI_PERSONA_LOCAL_SUBMISSIONS === '1';
}

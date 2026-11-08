export const localConsentVersion = 'local-test-1';

const consentFields = ['version', 'purpose', 'eligibility', 'dataUse', 'contact', 'retention', 'withdrawal'] as const;
export type Consent = Record<(typeof consentFields)[number], string>;
export type Source = 'local_test' | 'research';

function readConsent(input: string | undefined): Consent | null {
  try {
    const value = JSON.parse(input ?? 'null');
    if (!value || !consentFields.every((field) =>
      typeof value[field] === 'string' && value[field].trim() &&
      !/待定|待确认|占位|未填写|TODO|TBD|placeholder|REPLACE_WITH/i.test(value[field]))) return null;
    if (!/^[a-z0-9][a-z0-9._-]{0,79}$/i.test(value.version)) return null;
    return Object.fromEntries(consentFields.map((field) => [field, value[field].trim()])) as Consent;
  } catch {
    return null;
  }
}

export function collectionMode(env: NodeJS.ProcessEnv = process.env) {
  if (env.NODE_ENV === 'development' && env.AI_PERSONA_LOCAL_SUBMISSIONS === '1') {
    return { source: 'local_test', consentVersion: localConsentVersion } as const;
  }
  if (env.NODE_ENV !== 'production' || env.AI_PERSONA_COLLECTION_MODE !== 'research' ||
      env.AI_PERSONA_CONSENT_APPROVED !== '1') return null;

  const consent = readConsent(env.AI_PERSONA_RESEARCH_CONSENT);
  const origin = URL.parse(env.AI_PERSONA_RESEARCH_ORIGIN ?? '');
  const research = URL.parse(env.AI_PERSONA_RESEARCH_DATABASE_URL ?? '');
  const local = URL.parse(env.DATABASE_URL ?? '');
  const exportDatabase = URL.parse(env.AI_PERSONA_RESEARCH_EXPORT_DATABASE_URL ?? '');
  const endpoint = (url: URL) => [url.hostname, url.port || '5432', url.pathname].join(':');
  const secureDatabase = (url: URL | null) => url &&
    ['postgres:', 'postgresql:'].includes(url.protocol) && url.username &&
    url.searchParams.get('sslmode') === 'verify-full';
  const resultKey = env.AI_PERSONA_RESULT_KEY;
  const exportToken = env.AI_PERSONA_RESEARCH_EXPORT_TOKEN;
  const proxyKey = env.AI_PERSONA_EXPORT_PROXY_KEY;
  if (!consent || !origin || origin.protocol !== 'https:' || origin.origin !== env.AI_PERSONA_RESEARCH_ORIGIN ||
      !research || !exportDatabase || !secureDatabase(research) || !secureDatabase(exportDatabase) ||
      (local && endpoint(local) === endpoint(research)) || endpoint(research) !== endpoint(exportDatabase) ||
      research.username === exportDatabase.username ||
      !resultKey || !/^[0-9a-f]{64}$/i.test(resultKey) ||
      !exportToken || exportToken.length < 32 || !proxyKey || proxyKey.length < 32 ||
      new Set([resultKey, exportToken, proxyKey, env.AI_PERSONA_ADMIN_TOKEN]).size !== 4) return null;
  return { source: 'research', consentVersion: consent.version, consent, origin: origin.origin } as const;
}

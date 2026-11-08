import { createCipheriv, createDecipheriv, createHash, randomBytes } from 'node:crypto';
import type { Source } from './collection.ts';
import { uuidPattern } from './submissions.ts';

export const resultLifetime = 1800;

export function resultKey(source: Source) {
  const local = process.env.DATABASE_URL;
  const research = process.env.AI_PERSONA_RESULT_KEY;
  if (source === 'research' && research) return Buffer.from(research, 'hex');
  if (source === 'local_test' && local) return createHash('sha256').update('ai-persona-local-result:' + local).digest();
  throw new Error('Result credentials are unavailable.');
}

export function issueResultToken(id: string, source: Source, key: Buffer, now = Date.now()) {
  const iv = randomBytes(12);
  const cipher = createCipheriv('aes-256-gcm', key, iv);
  const payload = JSON.stringify({ id, source, expires: now + resultLifetime * 1000 });
  return Buffer.concat([iv, cipher.update(payload, 'utf8'), cipher.final(), cipher.getAuthTag()]).toString('base64url');
}

export function readResultToken(token: string, source: Source, key: Buffer, now = Date.now()) {
  if (!/^[\w-]{60,256}$/.test(token)) return null;
  try {
    const data = Buffer.from(token, 'base64url');
    if (data.toString('base64url') !== token) return null;
    const cipher = createDecipheriv('aes-256-gcm', key, data.subarray(0, 12));
    cipher.setAuthTag(data.subarray(-16));
    const { id, source: storedSource, expires } = JSON.parse(
      Buffer.concat([cipher.update(data.subarray(12, -16)), cipher.final()]).toString('utf8'),
    );
    return uuidPattern.test(id) && storedSource === source && Number.isFinite(expires) && expires > now ? id as string : null;
  } catch {
    return null;
  }
}

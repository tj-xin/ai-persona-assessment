import { NextResponse } from 'next/server';
import { database } from '../../../server/database';
import { collectionMode } from '../../../server/collection';
import { fixedWindow } from '../../../server/rate-limit';
import { issueResultToken, resultKey, resultLifetime } from '../../../server/result-token';
import { submitRequest } from '../../../server/submission-request';
import { resultCookie, saveSubmission } from '../../../server/submissions';

export const runtime = 'nodejs';
const limit = fixedWindow(90);

export async function POST(request: Request) {
  const headers = { 'Cache-Control': 'no-store' };
  const mode = collectionMode();
  if (!mode) {
    return NextResponse.json({ error: '测评暂未开放提交。' }, { status: 403, headers });
  }
  const host = request.headers.get('host') ?? '';
  const origin = mode.source === 'research' ? mode.origin
    : /^(?:localhost|127\.0\.0\.1|\[::1\])(?::\d+)?$/.test(host) ? 'http://' + host : null;
  if (!origin || request.headers.get('origin') !== origin) {
    return NextResponse.json({ error: '提交来源无效。' }, { status: 403, headers });
  }
  const retryAfter = limit();
  if (retryAfter) return NextResponse.json({ error: '提交过于频繁，请稍后重试。' }, {
    status: 429, headers: { ...headers, 'Retry-After': String(retryAfter) },
  });
  const result = await submitRequest(request, mode.consentVersion, (key, scored) =>
    saveSubmission(database(mode.source), key, scored, mode.source, mode.consentVersion));
  if (result.status !== 200) {
    return NextResponse.json({ error: result.error }, { status: result.status, headers });
  }
  const response = NextResponse.json({ saved: true }, { headers });
  response.cookies.set(resultCookie, issueResultToken(result.id, mode.source, resultKey(mode.source)), {
    httpOnly: true, secure: mode.source === 'research', sameSite: 'strict', path: '/assessment/result', maxAge: resultLifetime,
  });
  return response;
}

import { NextResponse } from 'next/server';
import { database, localSubmissionsEnabled } from '../../../server/database';
import { submitRequest } from '../../../server/submission-request';
import { resultCookie, saveSubmission } from '../../../server/submissions';

export const runtime = 'nodejs';

export async function POST(request: Request) {
  const headers = { 'Cache-Control': 'no-store' };
  if (!localSubmissionsEnabled()) {
    return NextResponse.json({ error: '测评暂未开放提交。' }, { status: 403, headers });
  }
  const result = await submitRequest(request, (key, scored) => saveSubmission(database(), key, scored));
  if (result.status !== 200) {
    return NextResponse.json({ error: result.error }, { status: result.status, headers });
  }
  const response = NextResponse.json({ saved: true }, { headers });
  response.cookies.set(resultCookie, result.id, { httpOnly: true, sameSite: 'strict', path: '/assessment/result', maxAge: 1800 });
  return response;
}

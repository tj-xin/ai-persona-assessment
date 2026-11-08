import { InvalidAnswersError, scoreSubmission } from './scoring.ts';
import { uuidPattern } from './submissions.ts';

export async function submitRequest(
  request: Request,
  save: (key: string, scored: ReturnType<typeof scoreSubmission>) => Promise<string | null>,
) {
  if (request.headers.get('content-type')?.split(';')[0].trim() !== 'application/json') {
    return { status: 415, error: '提交必须使用 JSON。' } as const;
  }
  const body = await request.json().catch(() => null);
  if (!body || typeof body.submissionKey !== 'string' || !uuidPattern.test(body.submissionKey)) {
    return { status: 400, error: '提交标识无效。' } as const;
  }
  try {
    const scored = scoreSubmission(body.answers);
    const id = await save(body.submissionKey, scored);
    return id
      ? { status: 200, id } as const
      : { status: 409, error: '此提交标识已用于另一份答案。请返回检查后重新提交。' } as const;
  } catch (error) {
    if (error instanceof InvalidAnswersError) return { status: 400, error: error.message } as const;
    return { status: 503, error: '答卷暂未确认保存。请保留当前页面并重试。' } as const;
  }
}

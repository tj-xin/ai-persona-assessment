import { InvalidAnswersError, scoreSubmission } from './scoring.ts';
import { uuidPattern } from './submissions.ts';

const maxBytes = 8192;

async function readBody(request: Request) {
  if (Number(request.headers.get('content-length')) > maxBytes) return { oversized: true } as const;
  const reader = request.body?.getReader();
  if (!reader) return { body: null };
  let bytes = 0;
  const decoder = new TextDecoder('utf-8', { fatal: true });
  let content = '';
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      bytes += value.byteLength;
      if (bytes > maxBytes) {
        void reader.cancel().catch(() => {});
        return { oversized: true } as const;
      }
      content += decoder.decode(value, { stream: true });
    }
    return { body: JSON.parse(content + decoder.decode()) };
  } catch {
    void reader.cancel().catch(() => {});
    return { body: null };
  } finally {
    reader.releaseLock();
  }
}

export async function submitRequest(
  request: Request,
  consentVersion: string,
  save: (key: string, scored: ReturnType<typeof scoreSubmission>) => Promise<string | null>,
) {
  if (request.headers.get('content-type')?.split(';')[0].trim() !== 'application/json') {
    return { status: 415, error: '提交必须使用 JSON。' } as const;
  }
  const parsed = await readBody(request);
  if (parsed.oversized) return { status: 413, error: '提交内容过大。' } as const;
  const { body } = parsed;
  if (!body || typeof body.submissionKey !== 'string' || !uuidPattern.test(body.submissionKey)) {
    return { status: 400, error: '提交标识无效。' } as const;
  }
  if (body.consent?.accepted !== true || body.consent.version !== consentVersion) {
    return { status: 400, error: '请先阅读并确认当前版本的知情同意。' } as const;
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

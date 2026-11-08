import { database } from '../../../../server/database';
import { collectionMode } from '../../../../server/collection';
import { exportResponse, matchesSecret } from '../../../../server/research-export';
import { fixedWindow } from '../../../../server/rate-limit';

export const runtime = 'nodejs';
const limit = fixedWindow(12);

export async function GET(request: Request) {
  const mode = collectionMode();
  if (!mode) return new Response(null, { status: 404, headers: { 'Cache-Control': 'no-store' } });
  const research = mode.source === 'research';
  const audit = (status: number) => console.info(JSON.stringify({
    event: 'ai_persona_csv_export', source: mode.source, status, at: new Date().toISOString(),
  }));
  if (research && !matchesSecret(request.headers.get('x-ai-persona-export-proxy') ?? '', process.env.AI_PERSONA_EXPORT_PROXY_KEY)) {
    audit(403);
    return new Response(null, { status: 403, headers: { 'Cache-Control': 'no-store' } });
  }
  const retryAfter = limit();
  if (retryAfter) return new Response(null, {
    status: 429, headers: { 'Cache-Control': 'no-store', 'Retry-After': String(retryAfter) },
  });
  const response = await exportResponse(request,
    research ? process.env.AI_PERSONA_RESEARCH_EXPORT_TOKEN : process.env.AI_PERSONA_ADMIN_TOKEN,
    () => database(mode.source, 'export'), mode.source);
  audit(response.status);
  return response;
}

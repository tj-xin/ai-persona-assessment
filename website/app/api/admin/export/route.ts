import { database } from '../../../../server/database';
import { exportResponse } from '../../../../server/research-export';

export const runtime = 'nodejs';

export function GET(request: Request) {
  return exportResponse(request, process.env.AI_PERSONA_ADMIN_TOKEN, database);
}

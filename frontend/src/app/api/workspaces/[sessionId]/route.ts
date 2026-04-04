import { proxyBackendRequest } from "@/lib/backend-proxy";

interface WorkspaceRouteContext {
  params: Promise<{
    sessionId: string;
  }>;
}

export async function GET(_: Request, context: WorkspaceRouteContext) {
  const { sessionId } = await context.params;
  return proxyBackendRequest(`/workspaces/${sessionId}`);
}

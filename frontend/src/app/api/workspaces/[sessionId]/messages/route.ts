import { NextResponse } from "next/server";
import { proxyBackendRequest } from "@/lib/backend-proxy";

interface MessageRouteContext {
  params: Promise<{
    sessionId: string;
  }>;
}

export async function POST(request: Request, context: MessageRouteContext) {
  const { sessionId } = await context.params;
  const body = (await request.json()) as { content?: string };
  const content = body.content?.trim();

  if (!content) {
    return NextResponse.json({ error: "Message content is required" }, { status: 400 });
  }

  return proxyBackendRequest(`/workspaces/${sessionId}/messages`, {
    method: "POST",
    body: JSON.stringify({ content }),
  });
}

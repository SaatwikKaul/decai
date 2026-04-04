import { proxyBackendRequest } from "@/lib/backend-proxy";

export async function GET() {
  return proxyBackendRequest("/sessions");
}

export async function POST(request: Request) {
  const formData = await request.formData();

  if (!formData.get("file")) {
    return Response.json({ error: "A CSV file is required" }, { status: 400 });
  }

  return proxyBackendRequest("/sessions", {
    method: "POST",
    body: formData,
  });
}

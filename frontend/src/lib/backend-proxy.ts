import { NextResponse } from "next/server";

const configuredBaseUrl =
  process.env.DECKI_BACKEND_URL?.replace(/\/$/, "") ??
  process.env.NEXT_PUBLIC_DECKI_API_BASE_URL?.replace(/\/$/, "") ??
  "http://127.0.0.1:8000";

export async function proxyBackendRequest(path: string, init?: RequestInit) {
  const isFormData = typeof FormData !== "undefined" && init?.body instanceof FormData;
  try {
    const response = await fetch(`${configuredBaseUrl}${path}`, {
      ...init,
      headers: {
        ...(isFormData ? {} : { "Content-Type": "application/json" }),
        ...(init?.headers ?? {}),
      },
      cache: "no-store",
    });

    const text = await response.text();
    const contentType = response.headers.get("content-type") ?? "application/json";

    return new NextResponse(text, {
      status: response.status,
      headers: {
        "Content-Type": contentType,
      },
    });
  } catch {
    return NextResponse.json(
      { error: "The backend API is unavailable." },
      { status: 502 },
    );
  }
}

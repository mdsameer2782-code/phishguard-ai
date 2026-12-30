import { NextRequest, NextResponse } from "next/server";

type Context = {
  params: Promise<{ path: string[] }>;
};

async function proxy(request: NextRequest, context: Context) {
  const { path } = await context.params;

  const allowed = [
    "dashboard",
    "history",
    "policies",
    "reports",
    "models",
  ];

  const trainingReview =
    path.length === 3 &&
    path[0] === "reports" &&
    /^\d+$/.test(path[1]) &&
    path[2] === "training-review" &&
    request.method === "POST";

  if (
    !trainingReview && (
    !allowed.includes(path[0]) ||
    path.length > 2 ||
    (path.length === 2 && !/^\d+$/.test(path[1]))
    )
  ) {
    return NextResponse.json(
      { detail: "Invalid endpoint" },
      { status: 404 }
    );
  }

  const backend = process.env.BACKEND_URL;
  const key = process.env.ADMIN_API_KEY;

  if (!backend || !key) {
    return NextResponse.json(
      { detail: "Backend configuration missing" },
      { status: 503 }
    );
  }

  const origin = request.headers.get("origin");

  const trustedOrigins = new Set([
    "http://127.0.0.1:3000", "http://127.0.0.1:3002", "http://localhost:3002",
    "http://localhost:3000",
  ]);

  if (
    request.method !== "GET" &&
    !trustedOrigins.has(origin ?? "")
  ) {
    return NextResponse.json(
      { detail: "Invalid request origin" },
      { status: 403 }
    );
  }

  const url =
    `${backend}/api/v1/admin/${path.join("/")}` +
    request.nextUrl.search;

  try {
    const response = await fetch(url, {
      method: request.method,
      headers: {
        "Content-Type": "application/json",
        "X-Admin-Key": key,
      },
      body: ["GET", "HEAD"].includes(request.method)
        ? undefined
        : await request.text(),
      cache: "no-store",
      signal: AbortSignal.timeout(15000),
    });

    return new NextResponse(await response.text(), {
      status: response.status,
      headers: {
        "Content-Type": "application/json",
        "Cache-Control": "no-store",
      },
    });
  } catch {
    return NextResponse.json(
      { detail: "Backend service unavailable" },
      { status: 503 }
    );
  }
}

export {
  proxy as GET,
  proxy as POST,
  proxy as PUT,
  proxy as PATCH,
  proxy as DELETE,
};


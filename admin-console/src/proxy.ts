import { NextRequest, NextResponse } from "next/server";
import { timingSafeEqual } from "node:crypto";

export function proxy(request: NextRequest) {
  const password = process.env.ADMIN_CONSOLE_PASSWORD;

  if (!password) {
    return new NextResponse(
      "Admin authentication is not configured.",
      { status: 503 }
    );
  }

  const authorization =
    request.headers.get("authorization") ?? "";

  const expected = Buffer.from(`admin:${password}`);

  let valid = false;

  if (authorization.startsWith("Basic ")) {
    try {
      const supplied = Buffer.from(
        authorization.slice(6),
        "base64"
      );

      valid =
        supplied.length === expected.length &&
        timingSafeEqual(supplied, expected);
    } catch {
      valid = false;
    }
  }

  if (!valid) {
    return new NextResponse(
      "Administrator authentication required.",
      {
        status: 401,
        headers: {
          "WWW-Authenticate":
            'Basic realm="PhishGuard Admin", charset="UTF-8"',
          "Cache-Control": "no-store",
        },
      }
    );
  }

  return NextResponse.next();
}

export const config = {
  matcher: [
    "/((?!_next/static|_next/image|favicon.ico).*)"
  ],
};

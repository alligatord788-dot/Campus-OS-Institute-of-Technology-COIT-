import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

// UX guard only: sends a signed-in user to their own portal. The API enforces access independently.
const HOME: Record<string, string> = { student: "/student", faculty: "/faculty", admin: "/admin" };

function roleFromToken(token: string | undefined): string | null {
  if (!token) return null;
  try {
    const part = token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/");
    const json = JSON.parse(atob(part + "=".repeat((4 - (part.length % 4)) % 4)));
    if (typeof json.exp === "number" && json.exp * 1000 < Date.now()) return null;
    return typeof json.role === "string" ? json.role : null;
  } catch {
    return null;
  }
}

export function proxy(request: NextRequest) {
  const { pathname } = request.nextUrl;
  const role = roleFromToken(request.cookies.get("cos_session")?.value);
  const tree = pathname.split("/")[1];
  if (tree in HOME) {
    if (!role) return NextResponse.redirect(new URL(`/login?next=${encodeURIComponent(pathname)}`, request.url));
    if (tree !== role) return NextResponse.redirect(new URL(HOME[role], request.url));
  }
  if (pathname === "/login" && role && HOME[role] && !request.nextUrl.searchParams.has("switch")) {
    return NextResponse.redirect(new URL(HOME[role], request.url));
  }
  return NextResponse.next();
}

export const config = { matcher: ["/student/:path*", "/faculty/:path*", "/admin/:path*", "/login"] };

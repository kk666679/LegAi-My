import { NextRequest, NextResponse } from "next/server";
import { loadMessages, getFallbackMessages } from "@/i18n/messages";
import { DEFAULT_LOCALE, normalizeLocale } from "@/i18n/config/locales";

export const runtime = "nodejs";

export async function GET(req: NextRequest) {
  const locale = normalizeLocale(req.nextUrl.searchParams.get("locale")) ?? DEFAULT_LOCALE;
  const messages = loadMessages(locale);
  const fallback = locale === DEFAULT_LOCALE ? undefined : getFallbackMessages();
  return NextResponse.json(
    { locale, messages, fallbackMessages: fallback },
    {
      headers: {
        "cache-control": "public, max-age=300, stale-while-revalidate=3600",
      },
    },
  );
}

// i18n/config/locales.ts

// ─────────────────────────────────────────────────────────────
// Locale union — BCP 47 identifiers
// ─────────────────────────────────────────────────────────────
export type Locale =
  | "en"
  | "ms"
  | "zh-CN"
  | "zh-TW"
  | "ar"
  | "id"
  | "th"
  | "vi"
  | "ja"
  | "ko"
  | "fr"
  | "es"
  // legacy/extra locales kept for compatibility
  | "tl"
  | "km"
  | "lo"
  | "my"
  | "bn"
  | "jv";

export const locales: Locale[] = [
  "en",
  "ms",
  "zh-CN",
  "zh-TW",
  "ar",
  "id",
  "th",
  "vi",
  "ja",
  "ko",
  "fr",
  "es",
  "tl",
  "km",
  "lo",
  "my",
  "bn",
  "jv",
];

export const defaultLocale: Locale = "en";
export const DEFAULT_LOCALE: Locale = defaultLocale;

/** Initial release languages shown prominently in switchers. */
export const PRIMARY_LOCALES: Locale[] = ["en", "ms", "zh-CN", "zh-TW"];
/** Future-ready languages (enabled but may fall back to English for missing keys). */
export const EXTENDED_LOCALES: Locale[] = ["ar", "id", "th", "vi", "ja", "ko", "fr", "es"];
/** Legacy locales retained for backward compatibility. */
export const LEGACY_LOCALES: Locale[] = ["tl", "km", "lo", "my", "bn", "jv"];

// ─────────────────────────────────────────────────────────────
// Display names (endonym)
// ─────────────────────────────────────────────────────────────
export const localeNames: Record<Locale, string> = {
  en: "English",
  ms: "Bahasa Melayu",
  "zh-CN": "简体中文",
  "zh-TW": "繁體中文",
  ar: "العربية",
  id: "Bahasa Indonesia",
  th: "ไทย",
  vi: "Tiếng Việt",
  ja: "日本語",
  ko: "한국어",
  fr: "Français",
  es: "Español",
  tl: "Tagalog",
  km: "ខ្មែរ",
  lo: "ລາວ",
  my: "မြန်မာ",
  bn: "বাংলা",
  jv: "Basa Jawa",
};

// ─────────────────────────────────────────────────────────────
// Text direction
// ─────────────────────────────────────────────────────────────
export const localeDirections: Record<Locale, "ltr" | "rtl"> = {
  en: "ltr",
  ms: "ltr",
  "zh-CN": "ltr",
  "zh-TW": "ltr",
  ar: "rtl",
  id: "ltr",
  th: "ltr",
  vi: "ltr",
  ja: "ltr",
  ko: "ltr",
  fr: "ltr",
  es: "ltr",
  tl: "ltr",
  km: "ltr",
  lo: "ltr",
  my: "ltr",
  bn: "ltr",
  jv: "ltr",
};

export const LOCALE_COOKIE = "lawmate_locale";
export const LOCALE_STORAGE_KEY = "lawmate.locale";

export interface LocaleMeta {
  code: Locale;
  name: string;
  englishName: string;
  flag: string;
  intlCode: string;
  region: string;
  country: string;
  /** UI fully translated? false => English fallback for missing keys. */
  ready: boolean;
  /** Show in primary language switchers by default. */
  primary?: boolean;
}

export const LOCALE_META: Record<Locale, LocaleMeta> = {
  en:      { code: "en",      name: "English",          englishName: "English (Malaysia)", flag: "🇲🇾", intlCode: "en-MY",  region: "MY", country: "Malaysia",    ready: true,  primary: true },
  ms:      { code: "ms",      name: "Bahasa Melayu",    englishName: "Malay",             flag: "🇲🇾", intlCode: "ms-MY",  region: "MY", country: "Malaysia",    ready: true,  primary: true },
  "zh-CN": { code: "zh-CN",   name: "简体中文",            englishName: "Chinese (Simplified)", flag: "🇨🇳", intlCode: "zh-CN", region: "CN", country: "China",    ready: true,  primary: true },
  "zh-TW": { code: "zh-TW",   name: "繁體中文",            englishName: "Chinese (Traditional)", flag: "🇹🇼", intlCode: "zh-TW", region: "TW", country: "Taiwan",  ready: true,  primary: true },
  ar:      { code: "ar",      name: "العربية",           englishName: "Arabic",            flag: "🇸🇦", intlCode: "ar-SA",  region: "SA", country: "Saudi Arabia", ready: false },
  id:      { code: "id",      name: "Bahasa Indonesia", englishName: "Indonesian",        flag: "🇮🇩", intlCode: "id-ID",  region: "ID", country: "Indonesia",   ready: true  },
  th:      { code: "th",      name: "ไทย",              englishName: "Thai",              flag: "🇹🇭", intlCode: "th-TH",  region: "TH", country: "Thailand",    ready: true  },
  vi:      { code: "vi",      name: "Tiếng Việt",       englishName: "Vietnamese",        flag: "🇻🇳", intlCode: "vi-VN",  region: "VN", country: "Vietnam",     ready: true  },
  ja:      { code: "ja",      name: "日本語",            englishName: "Japanese",          flag: "🇯🇵", intlCode: "ja-JP",  region: "JP", country: "Japan",       ready: false },
  ko:      { code: "ko",      name: "한국어",            englishName: "Korean",            flag: "🇰🇷", intlCode: "ko-KR",  region: "KR", country: "South Korea", ready: false },
  fr:      { code: "fr",      name: "Français",         englishName: "French",            flag: "🇫🇷", intlCode: "fr-FR",  region: "FR", country: "France",      ready: false },
  es:      { code: "es",      name: "Español",          englishName: "Spanish",           flag: "🇪🇸", intlCode: "es-ES",  region: "ES", country: "Spain",       ready: false },
  tl:      { code: "tl",      name: "Tagalog",          englishName: "Tagalog",           flag: "🇵🇭", intlCode: "fil-PH", region: "PH", country: "Philippines", ready: false },
  km:      { code: "km",      name: "ខ្មែរ",             englishName: "Khmer",             flag: "🇰🇭", intlCode: "km-KH",  region: "KH", country: "Cambodia",    ready: false },
  lo:      { code: "lo",      name: "ລາວ",              englishName: "Lao",               flag: "🇱🇦", intlCode: "lo-LA",  region: "LA", country: "Laos",        ready: false },
  my:      { code: "my",      name: "မြန်မာ",           englishName: "Burmese",           flag: "🇲🇲", intlCode: "my-MM",  region: "MM", country: "Myanmar",     ready: false },
  bn:      { code: "bn",      name: "বাংলা",             englishName: "Bengali",           flag: "🇧🇩", intlCode: "bn-BD",  region: "BD", country: "Bangladesh",  ready: false },
  jv:      { code: "jv",      name: "Basa Jawa",        englishName: "Javanese",          flag: "🇮🇩", intlCode: "jv-ID",  region: "ID", country: "Indonesia",   ready: false },
};

export function localeMeta(locale: Locale): LocaleMeta {
  return LOCALE_META[locale] ?? LOCALE_META[defaultLocale];
}

export function isLocale(value: string | undefined | null): value is Locale {
  return !!value && (locales as readonly string[]).includes(value);
}

export function normalizeLocale(value: string | undefined | null): Locale | null {
  if (!value) return null;
  const v = value.trim();
  if (!v) return null;
  if (isLocale(v)) return v;
  const lower = v.toLowerCase();
  // exact case-insensitive match
  const exact = locales.find((l) => l.toLowerCase() === lower);
  if (exact) return exact;
  // chinese aliases
  if (lower === "zh" || lower === "zh-hans" || lower === "zh-sg" || lower === "zh-my") return "zh-CN";
  if (lower === "zh-hant" || lower === "zh-hk" || lower === "zh-mo") return "zh-TW";
  // prefix match (en-MY -> en)
  const base = lower.split("-")[0];
  if (!base) return null;
  const baseMatch = locales.find((l) => l.toLowerCase() === base);
  if (baseMatch) return baseMatch;
  // legacy name
  if (base === "fil") return "tl";
  return null;
}

export function toLocale(value: string | undefined | null): Locale {
  return normalizeLocale(value) ?? defaultLocale;
}

export function detectFromHeader(header: string | null | undefined): Locale {
  if (!header) return defaultLocale;
  const parts = header
    .split(",")
    .map((p) => {
      const [lang, q] = p.trim().split(";");
      const quality = q?.startsWith("q=") ? parseFloat(q.slice(2)) : 1;
      return { lang: (lang ?? "").trim(), quality: Number.isFinite(quality) ? quality : 0 };
    })
    .sort((a, b) => b.quality - a.quality);

  for (const { lang } of parts) {
    const normalized = normalizeLocale(lang);
    if (normalized) return normalized;
  }
  return defaultLocale;
}

export function isReady(locale: Locale): boolean {
  return localeMeta(locale).ready;
}

export function readyLocales(): Locale[] {
  return locales.filter(isReady);
}

export function primaryLocales(): Locale[] {
  return PRIMARY_LOCALES.filter((l) => locales.includes(l));
}

export function resolveLocale(input: {
  cookieLocale?: string | null;
  userLocale?: string | null;
  orgLocale?: string | null;
  acceptLanguage?: string | null;
}): Locale {
  return (
    normalizeLocale(input.cookieLocale) ??
    normalizeLocale(input.userLocale) ??
    normalizeLocale(input.orgLocale) ??
    detectFromHeader(input.acceptLanguage) ??
    defaultLocale
  );
}

export const DEFAULT_TIMEZONE = "Asia/Kuala_Lumpur";
export const DEFAULT_CURRENCY = "MYR";
export const SUPPORTED_CURRENCIES = ["MYR", "USD", "SGD", "EUR", "GBP"] as const;
export type SupportedCurrency = (typeof SUPPORTED_CURRENCIES)[number];

export const LOCALE_DATE_FORMATS: Record<string, string> = {
  "en-MY": "dd/MM/yyyy",
  "ms-MY": "dd/MM/yyyy",
  "en": "dd/MM/yyyy",
  "ms": "dd/MM/yyyy",
};

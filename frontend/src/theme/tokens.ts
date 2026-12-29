/**
 * SportsIQ design tokens — WHOOP × Nike dark-gradient + subtle-glass direction.
 *
 * Obsidian carbon canvas, quiet radial depth, translucent frosted panels with
 * crisp 1px specular borders, high-contrast Space Grotesk / Inter typography
 * with tabular figures, and one restrained electric volt-mint accent reserved
 * for primary actions, live state, and precision score arcs.
 */

export const color = {
  // Obsidian base & atmospheric gradient stops
  bg: "#07090C",
  bgMid: "#0B1016",
  bgGlow: "#11221B", // restrained emerald-carbon atmospheric cast
  bgElevated: "#0E1319",
  bgElevated2: "#151C24",

  // Subtle glass surfaces
  glass: "rgba(255, 255, 255, 0.045)",
  glassStrong: "rgba(255, 255, 255, 0.075)",
  glassHighlight: "rgba(255, 255, 255, 0.14)",
  glassBorder: "rgba(255, 255, 255, 0.09)",
  glassDark: "rgba(10, 14, 19, 0.88)",
  line: "rgba(255, 255, 255, 0.09)",
  lineStrong: "rgba(255, 255, 255, 0.16)",

  // Ink hierarchy
  ink: "#F4F7F6",
  inkMuted: "#95A0AC",
  inkFaint: "#5B6673",

  // Signature accent — restrained volt-mint
  accent: "#B8FF3C",
  accentMint: "#22E58B",
  accentDim: "#7FB825",
  accentSoft: "rgba(184, 255, 60, 0.12)",
  accentBorder: "rgba(184, 255, 60, 0.30)",
  accentInk: "#07090C",

  // Semantic (Freedom-to-Play)
  hardFault: "#FF4D5E",
  softFault: "#F5B942",
  positive: "#22E58B",

  // Status tinted glass backgrounds
  hardFaultBg: "rgba(255, 77, 94, 0.12)",
  hardFaultBorder: "rgba(255, 77, 94, 0.32)",
  softFaultBg: "rgba(245, 185, 66, 0.11)",
  softFaultBorder: "rgba(245, 185, 66, 0.30)",
  positiveBg: "rgba(34, 229, 139, 0.11)",
  positiveBorder: "rgba(34, 229, 139, 0.28)",
} as const;

// Kept keyed by the locked API SportType enum so History/Detail never crash on legacy rows.
export const sportAccent: Record<
  "badminton" | "tennis" | "table_tennis" | "cricket_bowling" | "archery",
  { accent: string; bg: string; label: string }
> = {
  badminton: { accent: "#B8FF3C", bg: "rgba(184, 255, 60, 0.10)", label: "Badminton" },
  tennis: { accent: "#8CE063", bg: "rgba(140, 224, 99, 0.10)", label: "Tennis" },
  table_tennis: { accent: "#FF8A5C", bg: "rgba(255, 138, 92, 0.10)", label: "Table Tennis" },
  cricket_bowling: { accent: "#9DC5FF", bg: "rgba(157, 197, 255, 0.10)", label: "Cricket Bowling" },
  archery: { accent: "#E8B85B", bg: "rgba(232, 184, 91, 0.10)", label: "Archery" },
};

export const trendColor: Record<
  "improving" | "stable" | "declining" | "insufficient_data",
  string
> = {
  improving: color.positive,
  stable: color.softFault,
  declining: color.hardFault,
  insufficient_data: color.inkFaint,
};

export const trendLabel: Record<
  "improving" | "stable" | "declining" | "insufficient_data",
  string
> = {
  improving: "Improving",
  stable: "Stable",
  declining: "Declining",
  insufficient_data: "Building baseline",
};

export const space = {
  xs: 4,
  sm: 8,
  md: 12,
  lg: 20,
  xl: 28,
  xxl: 44,
} as const;

export const radius = {
  sm: 10,
  md: 16,
  lg: 24,
  xl: 30,
  pill: 999,
} as const;

export const font = {
  display: "SpaceGrotesk_700Bold",
  displayMedium: "SpaceGrotesk_500Medium",
  body: "Inter_400Regular",
  bodyMedium: "Inter_500Medium",
  bodySemibold: "Inter_600SemiBold",
} as const;

const tabular: ("tabular-nums")[] = ["tabular-nums"];

export const type = {
  hero: { fontFamily: font.display, fontSize: 36, lineHeight: 40, letterSpacing: -1.1 },
  h1: { fontFamily: font.display, fontSize: 30, lineHeight: 35, letterSpacing: -0.8 },
  h2: { fontFamily: font.display, fontSize: 22, lineHeight: 27, letterSpacing: -0.4 },
  h3: { fontFamily: font.displayMedium, fontSize: 17, lineHeight: 22, letterSpacing: -0.2 },
  scoreHuge: {
    fontFamily: font.display,
    fontSize: 58,
    lineHeight: 62,
    letterSpacing: -2,
    fontVariant: tabular,
  },
  statLarge: {
    fontFamily: font.display,
    fontSize: 28,
    lineHeight: 32,
    letterSpacing: -0.8,
    fontVariant: tabular,
  },
  body: { fontFamily: font.body, fontSize: 15, lineHeight: 22 },
  bodyMedium: { fontFamily: font.bodyMedium, fontSize: 15, lineHeight: 22 },
  small: { fontFamily: font.body, fontSize: 13, lineHeight: 18 },
  smallMedium: { fontFamily: font.bodyMedium, fontSize: 13, lineHeight: 18 },
  label: { fontFamily: font.bodySemibold, fontSize: 10, lineHeight: 14, letterSpacing: 1.4 },
};

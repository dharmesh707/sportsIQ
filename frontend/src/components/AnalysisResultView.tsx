import React from "react";
import { StyleSheet, Text, View } from "react-native";
import { AnalysisResult } from "@/api/types";
import { Card, SectionLabel } from "@/components/Primitives";
import { SportBadge } from "@/components/SportBadge";
import { ScoreRing } from "@/components/ScoreRing";
import { FaultCard } from "@/components/FaultCard";
import { CheckCircleIcon } from "@/components/Icons";
import { color, radius, space, type } from "@/theme/tokens";
import { formatActionLabel, formatMetricKey } from "@/utils/format";

export function AnalysisResultView({ result }: { result: AnalysisResult }) {
  const metricEntries = Object.entries(result.metrics ?? {});
  const jointEntries = Object.entries(result.jointAngles ?? {});
  const hardFaults = result.faults.filter((f) => f.type === "hard");
  const softFaults = result.faults.filter((f) => f.type === "soft");

  return (
    <View style={{ gap: space.lg }}>
      <View style={styles.header}>
        <SportBadge sportType={result.sportType} />
        <Text style={styles.actionLabel}>{formatActionLabel(result.actionLabel)}</Text>
      </View>

      <Card strong delay={40} style={styles.scoreCard}>
        <ScoreRing score={result.overallScore} sublabel="SMASH SCORE" />
        <Text style={styles.comparison}>{result.professionalComparison}</Text>
      </Card>

      {jointEntries.length > 0 && (
        <View>
          <SectionLabel>CONTACT ANGLES</SectionLabel>
          <View style={styles.angleGrid}>
            {jointEntries.map(([key, value], idx) => (
              <Card key={key} delay={80 + idx * 45} style={styles.angleCell}>
                <Text style={styles.angleValue}>
                  {typeof value === "number" ? `${value.toFixed(1)}°` : String(value)}
                </Text>
                <Text style={styles.angleLabel}>{formatMetricKey(key)}</Text>
              </Card>
            ))}
          </View>
        </View>
      )}

      {metricEntries.length > 0 && (
        <View>
          <SectionLabel>CAPTURE TELEMETRY</SectionLabel>
          <Card delay={180} style={styles.telemetryGrid}>
            {metricEntries.map(([key, value]) => (
              <View key={key} style={styles.telemetryCell}>
                <Text style={styles.telemetryValue}>
                  {typeof value === "number"
                    ? key === "detectionRate"
                      ? `${Math.round(value * 100)}%`
                      : Number.isInteger(value)
                        ? String(value)
                        : value.toFixed(1)
                    : String(value)}
                </Text>
                <Text style={styles.telemetryLabel}>{formatMetricKey(key)}</Text>
              </View>
            ))}
          </Card>
        </View>
      )}

      {result.strengths.length > 0 && (
        <View>
          <SectionLabel>IN RANGE</SectionLabel>
          <Card delay={220} style={{ gap: space.sm }}>
            {result.strengths.map((s, i) => (
              <View key={i} style={styles.positiveRow}>
                <CheckCircleIcon size={16} color={color.positive} />
                <Text style={styles.listItemPositive}>{s}</Text>
              </View>
            ))}
          </Card>
        </View>
      )}

      {hardFaults.length > 0 && (
        <View>
          <SectionLabel>{`HARD FAULTS · ${hardFaults.length}`}</SectionLabel>
          <View style={{ gap: space.sm }}>
            {hardFaults.map((f, i) => (
              <FaultCard key={i} fault={f} />
            ))}
          </View>
        </View>
      )}

      {softFaults.length > 0 && (
        <View>
          <SectionLabel>{`FORM NOTES · ${softFaults.length}`}</SectionLabel>
          <View style={{ gap: space.sm }}>
            {softFaults.map((f, i) => (
              <FaultCard key={i} fault={f} />
            ))}
          </View>
        </View>
      )}

      {result.recommendations.length > 0 && (
        <View>
          <SectionLabel>NEXT REP FOCUS</SectionLabel>
          <Card delay={260} style={{ gap: space.md }}>
            {result.recommendations.map((r, i) => (
              <View key={i} style={styles.recRow}>
                <View style={styles.recIndex}>
                  <Text style={styles.recIndexText}>{i + 1}</Text>
                </View>
                <Text style={styles.listItem}>{r}</Text>
              </View>
            ))}
          </Card>
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  header: { gap: space.sm },
  actionLabel: { ...type.hero, color: color.ink },
  scoreCard: { alignItems: "center", paddingVertical: space.xl + 4, gap: space.md },
  comparison: { ...type.small, color: color.inkMuted, textAlign: "center", paddingHorizontal: space.sm },
  angleGrid: { flexDirection: "row", flexWrap: "wrap", gap: space.sm },
  angleCell: { width: "48.6%", paddingVertical: space.md + 4, paddingHorizontal: space.md, gap: 4 },
  angleValue: { ...type.statLarge, color: color.ink },
  angleLabel: { ...type.small, color: color.inkMuted },
  telemetryGrid: { flexDirection: "row", flexWrap: "wrap", rowGap: space.md, columnGap: space.lg },
  telemetryCell: { width: "42%", gap: 2 },
  telemetryValue: { ...type.h2, color: color.ink, fontVariant: ["tabular-nums"] },
  telemetryLabel: { ...type.small, color: color.inkFaint },
  positiveRow: { flexDirection: "row", alignItems: "flex-start", gap: space.sm },
  listItemPositive: { ...type.body, color: color.ink, flex: 1 },
  recRow: { flexDirection: "row", alignItems: "flex-start", gap: space.md },
  recIndex: {
    width: 24,
    height: 24,
    borderRadius: radius.pill,
    backgroundColor: color.accentSoft,
    borderWidth: 1,
    borderColor: color.accentBorder,
    alignItems: "center",
    justifyContent: "center",
    marginTop: 1,
  },
  recIndexText: { ...type.smallMedium, color: color.accent, fontVariant: ["tabular-nums"] },
  listItem: { ...type.body, color: color.inkMuted, flex: 1 },
});

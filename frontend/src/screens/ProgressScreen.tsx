import React, { useCallback, useEffect, useState } from "react";
import { Dimensions, Pressable, StyleSheet, Text, View } from "react-native";
import { VictoryChart, VictoryLine, VictoryAxis, VictoryScatter } from "victory-native";
import { api } from "@/api/client";
import { ApiError, ProgressRange, ProgressResponse } from "@/api/types";
import { Screen, Card, SectionLabel } from "@/components/Primitives";
import { ErrorBanner } from "@/components/ErrorBanner";
import { EmptyState } from "@/components/EmptyState";
import { LoadingState } from "@/components/LoadingState";
import { color, radius, space, type } from "@/theme/tokens";
import { formatDateShort, formatFaultCode, formatPercent } from "@/utils/format";

const RANGES: { value: ProgressRange; label: string }[] = [
  { value: "7d", label: "7D" },
  { value: "30d", label: "30D" },
  { value: "90d", label: "90D" },
  { value: "all", label: "ALL" },
];

const CHART_WIDTH = Dimensions.get("window").width - space.lg * 4;

export default function ProgressScreen() {
  const [range, setRange] = useState<ProgressRange>("30d");
  const [data, setData] = useState<ProgressResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.progress("badminton", range);
      setData(res);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Couldn't load progress.");
    } finally {
      setLoading(false);
    }
  }, [range]);

  useEffect(() => {
    load();
  }, [load]);

  const hasData = (data?.dataPoints.length ?? 0) > 0;

  return (
    <Screen>
      <View style={styles.header}>
        <Text style={styles.kicker}>BADMINTON · TRENDS</Text>
        <Text style={styles.title}>Progress</Text>
      </View>

      <View style={styles.rangeRow}>
        {RANGES.map((r) => (
          <Pressable
            key={r.value}
            onPress={() => setRange(r.value)}
            style={[styles.rangeChip, range === r.value && styles.rangeChipActive]}
          >
            <Text style={[styles.rangeChipText, range === r.value && styles.rangeChipTextActive]}>
              {r.label}
            </Text>
          </Pressable>
        ))}
      </View>

      {loading ? (
        <LoadingState label="Computing trend…" />
      ) : error ? (
        <ErrorBanner message={error} onRetry={load} />
      ) : !data || !hasData ? (
        <EmptyState
          title="No trend data yet"
          body="Analyze a few badminton smashes and your score trajectory will appear here."
        />
      ) : (
        <>
          <Card strong delay={40} style={styles.baselineCard}>
            <View style={styles.baselineRow}>
              <View style={styles.baselineStat}>
                <Text style={styles.baselineValue}>{Math.round(data.baseline.initialScore)}</Text>
                <Text style={styles.baselineLabel}>BASELINE</Text>
              </View>
              <View style={styles.deltaPill}>
                <Text
                  style={[
                    styles.percentChange,
                    { color: data.baseline.percentChange >= 0 ? color.positive : color.hardFault },
                  ]}
                >
                  {formatPercent(data.baseline.percentChange)}
                </Text>
              </View>
              <View style={styles.baselineStat}>
                <Text style={[styles.baselineValue, { color: color.accent }]}>
                  {Math.round(data.baseline.currentScore)}
                </Text>
                <Text style={styles.baselineLabel}>CURRENT</Text>
              </View>
            </View>
            <Text style={styles.baselineNote}>
              Measured against your {formatDateShort(data.baseline.establishedAt)} baseline.
            </Text>
          </Card>

          <View>
            <SectionLabel>SCORE TRAJECTORY</SectionLabel>
            <Card delay={90} style={styles.chartCard}>
              <VictoryChart
                width={CHART_WIDTH}
                height={210}
                padding={{ top: 18, bottom: 32, left: 38, right: 16 }}
              >
                <VictoryAxis
                  tickFormat={(t: number) => formatDateShort(data.dataPoints[t]?.date ?? "")}
                  style={{
                    axis: { stroke: color.line },
                    tickLabels: { fill: color.inkFaint, fontSize: 9 },
                    grid: { stroke: "transparent" },
                  }}
                />
                <VictoryAxis
                  dependentAxis
                  style={{
                    axis: { stroke: "transparent" },
                    tickLabels: { fill: color.inkFaint, fontSize: 9 },
                    grid: { stroke: "rgba(255,255,255,0.06)", strokeDasharray: "3,5" },
                  }}
                />
                <VictoryLine
                  data={data.dataPoints.map((d, i) => ({ x: i, y: d.score }))}
                  interpolation="monotoneX"
                  style={{ data: { stroke: color.accent, strokeWidth: 2.5 } }}
                />
                <VictoryScatter
                  data={data.dataPoints.map((d, i) => ({ x: i, y: d.score }))}
                  size={4}
                  style={{ data: { fill: color.accent, stroke: color.bg, strokeWidth: 1.5 } }}
                />
              </VictoryChart>
            </Card>
          </View>

          {data.faultTrends.length > 0 && (
            <View>
              <SectionLabel>FAULT FREQUENCY</SectionLabel>
              <View style={{ gap: space.sm }}>
                {data.faultTrends.map((ft, i) => {
                  const total = ft.occurrences.reduce((s, o) => s + o.count, 0);
                  const accentColor = ft.faultType === "hard" ? color.hardFault : color.softFault;
                  return (
                    <Card key={i} style={styles.faultTrendRow}>
                      <View style={[styles.faultTrendDot, { backgroundColor: accentColor }]} />
                      <View style={{ flex: 1 }}>
                        <Text style={styles.faultTrendCode}>{formatFaultCode(ft.faultCode)}</Text>
                        <Text style={styles.faultTrendMeta}>
                          {total} occurrence{total === 1 ? "" : "s"} in range
                        </Text>
                      </View>
                      <Text style={[styles.faultTotal, { color: accentColor }]}>{total}</Text>
                    </Card>
                  );
                })}
              </View>
            </View>
          )}
        </>
      )}
    </Screen>
  );
}

const styles = StyleSheet.create({
  header: { gap: 4 },
  kicker: { ...type.label, color: color.accent },
  title: { ...type.hero, color: color.ink },
  rangeRow: {
    flexDirection: "row",
    gap: 4,
    backgroundColor: color.glass,
    borderWidth: 1,
    borderColor: color.glassBorder,
    borderRadius: radius.pill,
    padding: 4,
    alignSelf: "flex-start",
  },
  rangeChip: { paddingVertical: 7, paddingHorizontal: space.md + 2, borderRadius: radius.pill },
  rangeChipActive: { backgroundColor: color.accent },
  rangeChipText: { ...type.smallMedium, color: color.inkMuted, fontVariant: ["tabular-nums"] },
  rangeChipTextActive: { color: color.accentInk, fontWeight: "700" as const },
  baselineCard: { gap: space.md },
  baselineRow: { flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  baselineStat: { alignItems: "center", gap: 4 },
  baselineValue: { ...type.statLarge, color: color.ink },
  baselineLabel: { ...type.label, color: color.inkFaint },
  deltaPill: {
    backgroundColor: color.glassStrong,
    borderWidth: 1,
    borderColor: color.glassBorder,
    borderRadius: radius.pill,
    paddingVertical: 6,
    paddingHorizontal: 14,
  },
  percentChange: { ...type.smallMedium, fontVariant: ["tabular-nums"], fontWeight: "700" as const },
  baselineNote: { ...type.small, color: color.inkFaint, textAlign: "center" },
  chartCard: { paddingHorizontal: space.sm, alignItems: "center" },
  faultTrendRow: { flexDirection: "row", alignItems: "center", gap: space.sm },
  faultTrendDot: { width: 8, height: 8, borderRadius: 4 },
  faultTrendCode: { ...type.bodyMedium, color: color.ink },
  faultTrendMeta: { ...type.small, color: color.inkFaint },
  faultTotal: { ...type.h3, fontVariant: ["tabular-nums"] },
});

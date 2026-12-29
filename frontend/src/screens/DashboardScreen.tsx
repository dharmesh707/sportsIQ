import React, { useCallback, useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import { useFocusEffect, useNavigation } from "@react-navigation/native";
import { BottomTabNavigationProp } from "@react-navigation/bottom-tabs";
import { NativeStackNavigationProp } from "@react-navigation/native-stack";
import { CompositeNavigationProp } from "@react-navigation/native";
import { api } from "@/api/client";
import { ApiError, DashboardResponse } from "@/api/types";
import { MainTabParamList, RootStackParamList } from "@/navigation/types";
import { Screen, Card, PrimaryButton, SectionLabel } from "@/components/Primitives";
import { ErrorBanner } from "@/components/ErrorBanner";
import { EmptyState } from "@/components/EmptyState";
import { LoadingState } from "@/components/LoadingState";
import { ScoreRing } from "@/components/ScoreRing";
import { TrendPill } from "@/components/TrendPill";
import { ChevronRightIcon } from "@/components/Icons";
import { color, radius, space, type } from "@/theme/tokens";
import { formatFaultCode, formatRelativeDay } from "@/utils/format";

type Nav = CompositeNavigationProp<
  BottomTabNavigationProp<MainTabParamList, "DashboardTab">,
  NativeStackNavigationProp<RootStackParamList>
>;

export default function DashboardScreen() {
  const navigation = useNavigation<Nav>();
  const [data, setData] = useState<DashboardResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const res = await api.dashboard();
      setData(res);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Couldn't load your dashboard.");
    } finally {
      setLoading(false);
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      load();
    }, [load])
  );

  const badminton = data?.sportBreakdown.find((s) => s.sportType === "badminton");
  const recentBadminton = (data?.recentSessions ?? []).filter(
    (s) => s.sportType === "badminton"
  );
  const hasAnySessions = (badminton?.sessionCount ?? data?.summary.totalSessions ?? 0) > 0;

  return (
    <Screen>
      <View style={styles.header}>
        <Text style={styles.kicker}>SPORTSIQ · BADMINTON</Text>
        <Text style={styles.title}>Performance</Text>
      </View>

      {loading ? (
        <LoadingState label="Syncing sessions…" />
      ) : error ? (
        <ErrorBanner message={error} onRetry={load} />
      ) : !data || !hasAnySessions ? (
        <EmptyState
          title="No smashes analyzed yet"
          body="Record a 10-second badminton smash clip to establish your baseline score and angles."
          action={
            <PrimaryButton
              label="Capture first smash"
              onPress={() => navigation.navigate("AnalyzeTab")}
            />
          }
        />
      ) : (
        <>
          <Card strong delay={40} style={styles.heroCard}>
            <ScoreRing
              score={badminton ? badminton.averageScore : 0}
              size={180}
              sublabel="AVG SCORE"
            />
            <View style={styles.heroFooter}>
              {badminton ? <TrendPill trend={badminton.trend} /> : null}
              <Text style={styles.lastSeen}>
                Last rep {formatRelativeDay(badminton?.lastSessionAt ?? data.summary.lastSessionAt)}
              </Text>
            </View>
          </Card>

          <View style={styles.statStrip}>
            <Card delay={90} style={styles.statTile}>
              <Text style={styles.statValue}>
                {badminton?.sessionCount ?? data.summary.totalSessions}
              </Text>
              <Text style={styles.statLabel}>SESSIONS</Text>
            </Card>
            <Card delay={130} style={styles.statTile}>
              <Text style={[styles.statValue, { color: color.accent }]}>
                {data.summary.currentStreakDays}d
              </Text>
              <Text style={styles.statLabel}>STREAK</Text>
            </Card>
          </View>

          {recentBadminton.length > 0 && (
            <View>
              <SectionLabel>RECENT SMASHES</SectionLabel>
              <View style={{ gap: space.sm }}>
                {recentBadminton.map((s) => (
                  <Pressable
                    key={s.sessionId}
                    onPress={() =>
                      navigation.navigate("AnalysisDetail", { analysisId: s.sessionId })
                    }
                  >
                    <Card style={styles.sessionRow}>
                      <View style={{ flex: 1, gap: 3 }}>
                        <Text style={styles.sessionMeta}>
                          {formatRelativeDay(s.createdAt)}
                        </Text>
                        <Text style={styles.sessionFaults}>
                          {s.hardFaultCount} hard · {s.softFaultCount} note{s.softFaultCount === 1 ? "" : "s"}
                        </Text>
                      </View>
                      <Text style={styles.sessionScore}>{Math.round(s.score)}</Text>
                      <ChevronRightIcon size={18} color={color.inkFaint} />
                    </Card>
                  </Pressable>
                ))}
              </View>
            </View>
          )}

          {data.topFaults.length > 0 && (
            <View>
              <SectionLabel>RECURRING NOTES</SectionLabel>
              <Card delay={180} style={{ gap: space.sm }}>
                {data.topFaults.map((f, i) => (
                  <View key={i} style={styles.faultRow}>
                    <View
                      style={[
                        styles.faultDot,
                        {
                          backgroundColor:
                            f.faultType === "hard" ? color.hardFault : color.softFault,
                        },
                      ]}
                    />
                    <Text style={styles.faultText}>{formatFaultCode(f.faultCode)}</Text>
                    <View style={styles.countPill}>
                      <Text style={styles.faultCount}>×{f.occurrenceCount}</Text>
                    </View>
                  </View>
                ))}
              </Card>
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
  heroCard: { alignItems: "center", paddingVertical: space.xl, gap: space.md },
  heroFooter: { flexDirection: "row", alignItems: "center", gap: space.md },
  lastSeen: { ...type.small, color: color.inkMuted },
  statStrip: { flexDirection: "row", gap: space.sm },
  statTile: { flex: 1, alignItems: "center", paddingVertical: space.lg, gap: 4 },
  statValue: { ...type.statLarge, color: color.ink },
  statLabel: { ...type.label, color: color.inkFaint },
  sessionRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: space.md,
    paddingVertical: space.md + 2,
  },
  sessionMeta: { ...type.bodyMedium, color: color.ink },
  sessionFaults: { ...type.small, color: color.inkMuted },
  sessionScore: { ...type.h2, color: color.accent, fontVariant: ["tabular-nums"] },
  faultRow: { flexDirection: "row", alignItems: "center", gap: space.sm, paddingVertical: 4 },
  faultDot: { width: 8, height: 8, borderRadius: 4 },
  faultText: { ...type.body, color: color.ink, flex: 1 },
  countPill: {
    backgroundColor: color.glassStrong,
    borderRadius: radius.pill,
    paddingVertical: 2,
    paddingHorizontal: 10,
  },
  faultCount: { ...type.smallMedium, color: color.inkMuted, fontVariant: ["tabular-nums"] },
});

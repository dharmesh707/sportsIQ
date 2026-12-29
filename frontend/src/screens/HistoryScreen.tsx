import React, { useCallback, useEffect, useState } from "react";
import { FlatList, Pressable, StyleSheet, Text, View } from "react-native";
import { useNavigation } from "@react-navigation/native";
import { NativeStackNavigationProp } from "@react-navigation/native-stack";
import { SafeAreaView } from "react-native-safe-area-context";
import { api } from "@/api/client";
import { ApiError, AnalysisResultSummary } from "@/api/types";
import { RootStackParamList } from "@/navigation/types";
import { AmbientBackdrop } from "@/components/AmbientBackdrop";
import { Card } from "@/components/Primitives";
import { ErrorBanner } from "@/components/ErrorBanner";
import { EmptyState } from "@/components/EmptyState";
import { LoadingState } from "@/components/LoadingState";
import { ChevronRightIcon } from "@/components/Icons";
import { color, radius, space, type } from "@/theme/tokens";
import { formatActionLabel, formatDateTime } from "@/utils/format";

type Nav = NativeStackNavigationProp<RootStackParamList>;

export default function HistoryScreen() {
  const navigation = useNavigation<Nav>();
  const [items, setItems] = useState<AnalysisResultSummary[]>([]);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async (targetPage: number, replace: boolean) => {
    if (targetPage === 1) setLoading(true);
    else setLoadingMore(true);
    setError(null);
    try {
      const res = await api.history({
        page: targetPage,
        pageSize: 20,
        sportType: "badminton",
      });
      setItems((prev) => (replace ? res.analyses : [...prev, ...res.analyses]));
      setPage(res.pagination.page);
      setTotalPages(res.pagination.totalPages);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Couldn't load history.");
    } finally {
      setLoading(false);
      setLoadingMore(false);
    }
  }, []);

  useEffect(() => {
    load(1, true);
  }, [load]);

  const loadMore = () => {
    if (loadingMore || page >= totalPages) return;
    load(page + 1, false);
  };

  return (
    <View style={styles.root}>
      <AmbientBackdrop />
      <SafeAreaView style={styles.safe} edges={["top"]}>
        <View style={styles.headerBlock}>
          <Text style={styles.kicker}>BADMINTON · LOG</Text>
          <Text style={styles.title}>History</Text>
        </View>

        {loading ? (
          <LoadingState label="Loading sessions…" />
        ) : error ? (
          <View style={styles.padded}>
            <ErrorBanner message={error} onRetry={() => load(1, true)} />
          </View>
        ) : items.length === 0 ? (
          <View style={styles.padded}>
            <EmptyState
              title="No sessions yet"
              body="Analyze your first badminton smash to start logging form trends."
            />
          </View>
        ) : (
          <FlatList
            data={items}
            keyExtractor={(item) => item.analysisId}
            contentContainerStyle={styles.list}
            showsVerticalScrollIndicator={false}
            onEndReachedThreshold={0.4}
            onEndReached={loadMore}
            ListFooterComponent={
              loadingMore ? <LoadingState label="Loading more…" /> : null
            }
            renderItem={({ item }) => (
              <Pressable
                onPress={() =>
                  navigation.navigate("AnalysisDetail", {
                    analysisId: item.analysisId,
                  })
                }
              >
                <Card style={styles.row}>
                  <View style={styles.rowLeft}>
                    <Text style={styles.actionLabel}>
                      {formatActionLabel(item.actionLabel)}
                    </Text>
                    <Text style={styles.date}>{formatDateTime(item.createdAt)}</Text>
                    <View style={styles.badges}>
                      <Text style={styles.badgeText}>
                        {item.hardFaultCount} hard
                      </Text>
                      <Text style={styles.badgeSep}>·</Text>
                      <Text style={styles.badgeSoft}>
                        {item.softFaultCount} note{item.softFaultCount === 1 ? "" : "s"}
                      </Text>
                    </View>
                  </View>
                  <View style={styles.rowRight}>
                    <View style={styles.scorePill}>
                      <Text style={styles.score}>
                        {Math.round(item.overallScore)}
                      </Text>
                    </View>
                    <ChevronRightIcon size={18} color={color.inkFaint} />
                  </View>
                </Card>
              </Pressable>
            )}
          />
        )}
      </SafeAreaView>
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: color.bg },
  safe: { flex: 1 },
  headerBlock: { paddingHorizontal: space.lg, paddingTop: space.lg, paddingBottom: space.sm, gap: 4 },
  kicker: { ...type.label, color: color.accent },
  title: { ...type.hero, color: color.ink },
  padded: { padding: space.lg },
  list: { padding: space.lg, paddingBottom: 112, gap: space.sm },
  row: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", paddingVertical: space.md + 4 },
  rowLeft: { flex: 1, gap: 4 },
  actionLabel: { ...type.h3, color: color.ink },
  date: { ...type.small, color: color.inkMuted },
  badges: { flexDirection: "row", alignItems: "center", gap: 6, marginTop: 2 },
  badgeText: { ...type.smallMedium, color: color.hardFault },
  badgeSep: { ...type.small, color: color.inkFaint },
  badgeSoft: { ...type.smallMedium, color: color.softFault },
  rowRight: { flexDirection: "row", alignItems: "center", gap: space.sm },
  scorePill: {
    minWidth: 50,
    paddingVertical: 6,
    paddingHorizontal: 10,
    borderRadius: radius.pill,
    backgroundColor: color.accentSoft,
    borderWidth: 1,
    borderColor: color.accentBorder,
    alignItems: "center",
  },
  score: { ...type.h3, color: color.accent, fontVariant: ["tabular-nums"] },
});

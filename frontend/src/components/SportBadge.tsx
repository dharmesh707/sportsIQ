import React from "react";
import { StyleSheet, Text, View } from "react-native";
import { SportType } from "@/api/types";
import { radius, type } from "@/theme/tokens";
import { getSportMeta } from "@/utils/sportMeta";

export function SportBadge({ sportType }: { sportType: SportType }) {
  const meta = getSportMeta(sportType);
  return (
    <View style={[styles.badge, { backgroundColor: meta.bg, borderColor: "rgba(255,255,255,0.12)" }]}>
      <View style={[styles.dot, { backgroundColor: meta.accent }]} />
      <Text style={[styles.text, { color: meta.accent }]}>{meta.label.toUpperCase()}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  badge: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    alignSelf: "flex-start",
    borderWidth: 1,
    borderRadius: radius.pill,
    paddingVertical: 4,
    paddingHorizontal: 10,
  },
  dot: { width: 5, height: 5, borderRadius: 3 },
  text: { ...type.label },
});

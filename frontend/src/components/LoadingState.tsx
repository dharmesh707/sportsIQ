import React from "react";
import { ActivityIndicator, StyleSheet, Text, View } from "react-native";
import { color, radius, space, type } from "@/theme/tokens";

export function LoadingState({ label = "Loading…" }: { label?: string }) {
  return (
    <View style={styles.wrap}>
      <View style={styles.ring}>
        <ActivityIndicator color={color.accent} size="small" />
      </View>
      <Text style={styles.label}>{label}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { alignItems: "center", justifyContent: "center", paddingVertical: space.xxl, gap: space.md },
  ring: {
    width: 44,
    height: 44,
    borderRadius: radius.pill,
    backgroundColor: color.glass,
    borderWidth: 1,
    borderColor: color.glassBorder,
    alignItems: "center",
    justifyContent: "center",
  },
  label: { ...type.smallMedium, color: color.inkMuted, letterSpacing: 0.2 },
});

import React from "react";
import { StyleSheet, Text, View } from "react-native";
import { color, radius, space, type } from "@/theme/tokens";

interface Props {
  title: string;
  body: string;
  action?: React.ReactNode;
}

export function EmptyState({ title, body, action }: Props) {
  return (
    <View style={styles.wrap}>
      <View style={styles.mark} />
      <Text style={styles.title}>{title}</Text>
      <Text style={styles.body}>{body}</Text>
      {action ? <View style={{ marginTop: space.md }}>{action}</View> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: {
    backgroundColor: color.glass,
    borderWidth: 1,
    borderColor: color.glassBorder,
    borderTopColor: color.glassHighlight,
    borderRadius: radius.lg,
    alignItems: "center",
    paddingVertical: space.xxl,
    paddingHorizontal: space.xl,
    gap: space.sm,
  },
  mark: {
    width: 32,
    height: 3,
    borderRadius: 2,
    backgroundColor: color.accent,
    marginBottom: space.sm,
  },
  title: { ...type.h3, color: color.ink, textAlign: "center" },
  body: { ...type.body, color: color.inkMuted, textAlign: "center" },
});

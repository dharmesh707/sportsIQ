import React from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import { AlertIcon } from "@/components/Icons";
import { color, radius, space, type } from "@/theme/tokens";

interface Props {
  message: string;
  onRetry?: () => void;
}

export function ErrorBanner({ message, onRetry }: Props) {
  return (
    <View style={styles.wrap}>
      <View style={styles.row}>
        <AlertIcon size={16} color={color.hardFault} />
        <Text style={styles.text}>{message}</Text>
      </View>
      {onRetry ? (
        <Pressable onPress={onRetry} style={styles.retryBtn} hitSlop={8}>
          <Text style={styles.retryText}>Try again</Text>
        </Pressable>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: {
    backgroundColor: color.hardFaultBg,
    borderWidth: 1,
    borderColor: color.hardFaultBorder,
    borderRadius: radius.md,
    padding: space.md + 2,
    gap: space.sm,
  },
  row: { flexDirection: "row", alignItems: "flex-start", gap: space.sm },
  text: { ...type.smallMedium, color: color.ink, flex: 1 },
  retryBtn: {
    alignSelf: "flex-start",
    paddingVertical: 6,
    paddingHorizontal: space.md,
    borderRadius: radius.pill,
    backgroundColor: color.hardFault,
  },
  retryText: { ...type.smallMedium, color: color.accentInk, fontWeight: "700" as const },
});

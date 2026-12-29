import React from "react";
import { StyleSheet, Text, View } from "react-native";
import { Fault } from "@/api/types";
import { AlertIcon } from "@/components/Icons";
import { color, radius, space, type } from "@/theme/tokens";
import { formatFaultCode } from "@/utils/format";

/**
 * Freedom-to-Play fault card: hard faults carry red tinted glass, soft coaching
 * notes carry amber tinted glass. Always cites the frame number and source.
 */
export function FaultCard({ fault }: { fault: Fault }) {
  const isHard = fault.type === "hard";
  const accentColor = isHard ? color.hardFault : color.softFault;
  const bg = isHard ? color.hardFaultBg : color.softFaultBg;
  const border = isHard ? color.hardFaultBorder : color.softFaultBorder;

  return (
    <View style={[styles.wrap, { backgroundColor: bg, borderColor: border }]}>
      <View style={styles.headerRow}>
        <View style={styles.kindRow}>
          <AlertIcon size={14} color={accentColor} />
          <Text style={[styles.kind, { color: accentColor }]}>
            {isHard ? "HARD FAULT" : "FORM NOTE"}
          </Text>
        </View>
        <View style={styles.framePill}>
          <Text style={styles.frame}>F{fault.frame}</Text>
        </View>
      </View>
      <Text style={styles.code}>{formatFaultCode(fault.faultCode)}</Text>
      <Text style={styles.description}>{fault.description}</Text>
      {fault.referenceSource ? (
        <Text style={styles.reference}>{fault.referenceSource}</Text>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: {
    borderRadius: radius.md,
    borderWidth: 1,
    padding: space.lg,
    gap: 6,
  },
  headerRow: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  kindRow: { flexDirection: "row", alignItems: "center", gap: 6 },
  kind: { ...type.label },
  framePill: {
    backgroundColor: "rgba(0,0,0,0.28)",
    borderRadius: radius.pill,
    paddingVertical: 2,
    paddingHorizontal: 8,
  },
  frame: { ...type.small, color: color.inkMuted, fontVariant: ["tabular-nums"] },
  code: { ...type.h3, color: color.ink, marginTop: 2 },
  description: { ...type.body, color: color.inkMuted },
  reference: { ...type.small, color: color.inkFaint, marginTop: 2 },
});

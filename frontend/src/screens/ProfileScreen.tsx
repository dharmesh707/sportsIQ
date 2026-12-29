import React from "react";
import { StyleSheet, Text, View } from "react-native";
import { Screen, Card, SecondaryButton, SectionLabel } from "@/components/Primitives";
import { useAuth } from "@/context/AuthContext";
import { color, radius, space, type } from "@/theme/tokens";
import { formatDateTime } from "@/utils/format";

export default function ProfileScreen() {
  const { user, logout } = useAuth();

  return (
    <Screen>
      <View style={styles.header}>
        <Text style={styles.kicker}>ACCOUNT</Text>
        <Text style={styles.title}>Profile</Text>
      </View>

      <Card strong delay={40} style={styles.card}>
        <View style={styles.avatarRing}>
          <View style={styles.avatar}>
            <Text style={styles.avatarInitial}>
              {user?.email?.charAt(0).toUpperCase() ?? "?"}
            </Text>
          </View>
        </View>
        <Text style={styles.email}>{user?.email ?? "—"}</Text>
        {user?.createdAt ? (
          <Text style={styles.meta}>Member since {formatDateTime(user.createdAt)}</Text>
        ) : null}
      </Card>

      <View>
        <SectionLabel>MODE</SectionLabel>
        <Card delay={90} style={styles.modeRow}>
          <View style={{ flex: 1, gap: 2 }}>
            <Text style={styles.modeTitle}>Badminton Smash</Text>
            <Text style={styles.modeSub}>RTMPose lightweight · Demonstration reference</Text>
          </View>
          <View style={styles.activePill}>
            <Text style={styles.activePillText}>ACTIVE</Text>
          </View>
        </Card>
      </View>

      <SecondaryButton label="Log out" onPress={logout} />
    </Screen>
  );
}

const styles = StyleSheet.create({
  header: { gap: 4 },
  kicker: { ...type.label, color: color.accent },
  title: { ...type.hero, color: color.ink },
  card: { alignItems: "center", gap: space.sm, paddingVertical: space.xl },
  avatarRing: {
    width: 82,
    height: 82,
    borderRadius: radius.pill,
    borderWidth: 1.5,
    borderColor: color.accentBorder,
    backgroundColor: color.accentSoft,
    alignItems: "center",
    justifyContent: "center",
    marginBottom: space.xs,
  },
  avatar: {
    width: 66,
    height: 66,
    borderRadius: radius.pill,
    backgroundColor: color.accent,
    alignItems: "center",
    justifyContent: "center",
  },
  avatarInitial: { ...type.h1, color: color.accentInk },
  email: { ...type.h3, color: color.ink },
  meta: { ...type.small, color: color.inkMuted },
  modeRow: { flexDirection: "row", alignItems: "center", gap: space.md },
  modeTitle: { ...type.bodyMedium, color: color.ink },
  modeSub: { ...type.small, color: color.inkMuted },
  activePill: {
    backgroundColor: color.accentSoft,
    borderWidth: 1,
    borderColor: color.accentBorder,
    borderRadius: radius.pill,
    paddingVertical: 4,
    paddingHorizontal: 10,
  },
  activePillText: { ...type.label, color: color.accent },
});

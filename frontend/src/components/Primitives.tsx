import React from "react";
import {
  ActivityIndicator,
  Pressable,
  ScrollView,
  StyleProp,
  StyleSheet,
  Text,
  TextInput,
  TextInputProps,
  View,
  ViewStyle,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import Animated, {
  FadeInDown,
  useAnimatedStyle,
  useSharedValue,
  withSpring,
} from "react-native-reanimated";
import { AmbientBackdrop } from "@/components/AmbientBackdrop";
import { color, radius, space, type } from "@/theme/tokens";

const AnimatedPressable = Animated.createAnimatedComponent(Pressable);

export function Screen({
  children,
  scroll = true,
  padded = true,
}: {
  children: React.ReactNode;
  scroll?: boolean;
  padded?: boolean;
}) {
  return (
    <View style={styles.root}>
      <AmbientBackdrop />
      <SafeAreaView style={styles.safe} edges={["top"]}>
        {scroll ? (
          <ScrollView
            style={styles.flex}
            contentContainerStyle={padded ? styles.padded : undefined}
            showsVerticalScrollIndicator={false}
          >
            {children}
          </ScrollView>
        ) : (
          <View style={[styles.flex, padded ? styles.paddedNoScroll : undefined]}>
            {children}
          </View>
        )}
      </SafeAreaView>
    </View>
  );
}

/**
 * Subtle frosted dark-glass card with a 1px specular edge highlight.
 * Uses Reanimated for a calm, weighted entrance when `delay` is supplied.
 */
export function Card({
  children,
  style,
  delay,
  strong = false,
}: {
  children: React.ReactNode;
  style?: StyleProp<ViewStyle>;
  delay?: number;
  strong?: boolean;
}) {
  const cardStyle = [styles.card, strong && styles.cardStrong, style];
  if (typeof delay === "number") {
    return (
      <Animated.View
        entering={FadeInDown.delay(delay).duration(360).springify().damping(22)}
        style={cardStyle}
      >
        {children}
      </Animated.View>
    );
  }
  return <View style={cardStyle}>{children}</View>;
}

export function SectionLabel({ children }: { children: string }) {
  return <Text style={styles.sectionLabel}>{children}</Text>;
}

export function PrimaryButton({
  label,
  onPress,
  loading,
  disabled,
  icon,
}: {
  label: string;
  onPress: () => void;
  loading?: boolean;
  disabled?: boolean;
  icon?: React.ReactNode;
}) {
  const scale = useSharedValue(1);
  const animatedStyle = useAnimatedStyle(() => ({
    transform: [{ scale: scale.value }],
  }));

  return (
    <AnimatedPressable
      onPress={onPress}
      disabled={disabled || loading}
      onPressIn={() => {
        scale.value = withSpring(0.97, { damping: 18, stiffness: 320 });
      }}
      onPressOut={() => {
        scale.value = withSpring(1, { damping: 18, stiffness: 320 });
      }}
      style={[
        styles.primaryBtn,
        (disabled || loading) && styles.btnDisabled,
        animatedStyle,
      ]}
    >
      {loading ? (
        <ActivityIndicator color={color.accentInk} />
      ) : (
        <View style={styles.btnContent}>
          {icon}
          <Text style={styles.primaryBtnText}>{label}</Text>
        </View>
      )}
    </AnimatedPressable>
  );
}

export function SecondaryButton({
  label,
  onPress,
  disabled,
  icon,
}: {
  label: string;
  onPress: () => void;
  disabled?: boolean;
  icon?: React.ReactNode;
}) {
  const scale = useSharedValue(1);
  const animatedStyle = useAnimatedStyle(() => ({
    transform: [{ scale: scale.value }],
  }));

  return (
    <AnimatedPressable
      onPress={onPress}
      disabled={disabled}
      onPressIn={() => {
        scale.value = withSpring(0.975, { damping: 18, stiffness: 320 });
      }}
      onPressOut={() => {
        scale.value = withSpring(1, { damping: 18, stiffness: 320 });
      }}
      style={[styles.secondaryBtn, disabled && styles.btnDisabled, animatedStyle]}
    >
      <View style={styles.btnContent}>
        {icon}
        <Text style={styles.secondaryBtnText}>{label}</Text>
      </View>
    </AnimatedPressable>
  );
}

export function FieldLabel({ children }: { children: string }) {
  return <Text style={styles.fieldLabel}>{children}</Text>;
}

export function TextField(props: TextInputProps) {
  return (
    <TextInput
      placeholderTextColor={color.inkFaint}
      style={styles.input}
      {...props}
    />
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: color.bg },
  safe: { flex: 1 },
  flex: { flex: 1 },
  padded: { padding: space.lg, paddingBottom: 112, gap: space.lg },
  paddedNoScroll: { padding: space.lg, paddingBottom: 100, gap: space.lg },
  card: {
    backgroundColor: color.glass,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: color.glassBorder,
    borderTopColor: color.glassHighlight,
    padding: space.lg,
    gap: space.sm,
  },
  cardStrong: {
    backgroundColor: color.glassStrong,
    borderColor: color.lineStrong,
  },
  sectionLabel: { ...type.label, color: color.inkFaint, marginBottom: space.sm, marginLeft: 2 },
  primaryBtn: {
    backgroundColor: color.accent,
    borderRadius: radius.pill,
    paddingVertical: 16,
    paddingHorizontal: space.lg,
    alignItems: "center",
    justifyContent: "center",
    shadowColor: color.accent,
    shadowOffset: { width: 0, height: 6 },
    shadowOpacity: 0.22,
    shadowRadius: 16,
    elevation: 6,
  },
  primaryBtnText: { ...type.bodyMedium, color: color.accentInk, fontWeight: "700" as const, letterSpacing: -0.2 },
  secondaryBtn: {
    backgroundColor: color.glass,
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: color.glassBorder,
    borderTopColor: color.glassHighlight,
    paddingVertical: 14,
    paddingHorizontal: space.lg,
    alignItems: "center",
    justifyContent: "center",
  },
  secondaryBtnText: { ...type.bodyMedium, color: color.ink },
  btnContent: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: space.sm },
  btnDisabled: { opacity: 0.42 },
  fieldLabel: { ...type.label, color: color.inkMuted, marginLeft: 2 },
  input: {
    backgroundColor: color.glass,
    borderWidth: 1,
    borderColor: color.glassBorder,
    borderRadius: radius.md,
    paddingVertical: 14,
    paddingHorizontal: space.md + 2,
    color: color.ink,
    fontFamily: type.body.fontFamily,
    fontSize: type.body.fontSize,
  },
});

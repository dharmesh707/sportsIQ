import React, { useEffect } from "react";
import { StyleSheet, Text, View } from "react-native";
import Svg, { Circle, Defs, LinearGradient, Stop } from "react-native-svg";
import Animated, {
  Easing,
  useAnimatedProps,
  useSharedValue,
  withTiming,
} from "react-native-reanimated";
import { color, type } from "@/theme/tokens";

const AnimatedCircle = Animated.createAnimatedComponent(Circle);

interface Props {
  score: number; // 0-100
  size?: number;
  strokeWidth?: number;
  accent?: string;
  sublabel?: string;
}

/**
 * WHOOP-inspired 270° instrument arc with animated sweep on mount/update,
 * volt-to-mint gradient stroke, and crisp tabular score readout.
 */
export function ScoreRing({
  score,
  size = 188,
  strokeWidth = 11,
  accent,
  sublabel = "SMASH SCORE",
}: Props) {
  const clamped = Math.max(0, Math.min(100, score));
  const radiusPx = (size - strokeWidth * 2) / 2;
  const circumference = 2 * Math.PI * radiusPx;
  const arcFraction = 0.75;
  const trackLength = circumference * arcFraction;
  const rotation = 135;

  const progress = useSharedValue(0);

  useEffect(() => {
    progress.value = withTiming(clamped / 100, {
      duration: 850,
      easing: Easing.out(Easing.cubic),
    });
  }, [clamped, progress]);

  const animatedProps = useAnimatedProps(() => ({
    strokeDashoffset: trackLength * (1 - progress.value),
  }));

  const gradEnd = accent ?? color.accentMint;
  const gradStart = accent ?? color.accent;

  return (
    <View style={{ width: size, height: size, alignItems: "center", justifyContent: "center" }}>
      <Svg
        width={size}
        height={size}
        style={{ position: "absolute", transform: [{ rotate: `${rotation}deg` }] }}
      >
        <Defs>
          <LinearGradient id="scoreGrad" x1="0%" y1="0%" x2="100%" y2="100%">
            <Stop offset="0%" stopColor={gradStart} stopOpacity="1" />
            <Stop offset="100%" stopColor={gradEnd} stopOpacity="1" />
          </LinearGradient>
        </Defs>
        {/* Subtle outer track halo */}
        <Circle
          cx={size / 2}
          cy={size / 2}
          r={radiusPx}
          stroke="rgba(255,255,255,0.06)"
          strokeWidth={strokeWidth}
          fill="none"
          strokeDasharray={`${trackLength} ${circumference}`}
          strokeLinecap="round"
        />
        {/* Animated gradient progress arc */}
        <AnimatedCircle
          cx={size / 2}
          cy={size / 2}
          r={radiusPx}
          stroke="url(#scoreGrad)"
          strokeWidth={strokeWidth}
          fill="none"
          strokeDasharray={`${trackLength} ${circumference}`}
          strokeLinecap="round"
          animatedProps={animatedProps}
        />
      </Svg>
      <Text style={styles.score}>{Math.round(clamped)}</Text>
      {sublabel ? <Text style={styles.sublabel}>{sublabel}</Text> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  score: { ...type.scoreHuge, color: color.ink },
  sublabel: { ...type.label, color: color.inkMuted, marginTop: 2 },
});

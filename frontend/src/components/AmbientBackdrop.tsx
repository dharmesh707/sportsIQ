import React from "react";
import { StyleSheet, View } from "react-native";
import Svg, { Defs, LinearGradient, RadialGradient, Rect, Stop } from "react-native-svg";
import { color } from "@/theme/tokens";

/**
 * Full-bleed obsidian gradient canvas with two restrained atmospheric light
 * pools (deep emerald-carbon top-right, cool slate bottom-left) so every
 * translucent glass card reads with subtle depth without loud neon clutter.
 */
export function AmbientBackdrop() {
  return (
    <View pointerEvents="none" style={StyleSheet.absoluteFill}>
      <Svg width="100%" height="100%" viewBox="0 0 100 100" preserveAspectRatio="none">
        <Defs>
          <LinearGradient id="baseGrad" x1="0" y1="0" x2="0.4" y2="1">
            <Stop offset="0" stopColor={color.bgMid} stopOpacity="1" />
            <Stop offset="0.52" stopColor={color.bg} stopOpacity="1" />
            <Stop offset="1" stopColor="#050709" stopOpacity="1" />
          </LinearGradient>
          <RadialGradient id="topGlow" cx="82%" cy="6%" rx="62%" ry="42%">
            <Stop offset="0" stopColor="#1B3A2C" stopOpacity="0.42" />
            <Stop offset="0.55" stopColor="#0F201B" stopOpacity="0.16" />
            <Stop offset="1" stopColor={color.bg} stopOpacity="0" />
          </RadialGradient>
          <RadialGradient id="sideGlow" cx="12%" cy="76%" rx="55%" ry="38%">
            <Stop offset="0" stopColor="#122130" stopOpacity="0.34" />
            <Stop offset="1" stopColor={color.bg} stopOpacity="0" />
          </RadialGradient>
        </Defs>
        <Rect x="0" y="0" width="100" height="100" fill="url(#baseGrad)" />
        <Rect x="0" y="0" width="100" height="100" fill="url(#topGlow)" />
        <Rect x="0" y="0" width="100" height="100" fill="url(#sideGlow)" />
      </Svg>
    </View>
  );
}

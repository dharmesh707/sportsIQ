import React, { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import * as ImagePicker from "expo-image-picker";
import { Video, ResizeMode } from "expo-av";
import { api } from "@/api/client";
import { ApiError, AnalysisResult } from "@/api/types";
import {
  Screen,
  Card,
  PrimaryButton,
  SecondaryButton,
  SectionLabel,
} from "@/components/Primitives";
import { ErrorBanner } from "@/components/ErrorBanner";
import { LoadingState } from "@/components/LoadingState";
import { AnalysisResultView } from "@/components/AnalysisResultView";
import { GalleryIcon, VideoCameraIcon } from "@/components/Icons";
import { color, radius, space, type } from "@/theme/tokens";

const MAX_DURATION_MS = 10_500;
const MAX_VIDEO_BYTES = 30 * 1024 * 1024;

type Stage = "idle" | "uploading" | "done" | "error";

interface PickedClip {
  uri: string;
  name: string;
  type: string;
  durationSec?: number;
  sizeMb?: number;
}

const CAPTURE_TIPS = [
  "Full body in frame (head to ankles)",
  "Side or diagonal angle",
  "3–10 seconds · under 30 MB",
];

export default function AnalyzeScreen() {
  const [video, setVideo] = useState<PickedClip | null>(null);
  const [stage, setStage] = useState<Stage>("idle");
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [result, setResult] = useState<AnalysisResult | null>(null);

  const acceptAsset = (asset: ImagePicker.ImagePickerAsset) => {
    if (typeof asset.duration === "number" && asset.duration > MAX_DURATION_MS) {
      setErrorMessage("Please record or choose a clip that is 10 seconds or shorter.");
      return;
    }
    if (typeof asset.fileSize === "number" && asset.fileSize > MAX_VIDEO_BYTES) {
      setErrorMessage("That video exceeds the 30 MB upload limit. Try a shorter clip.");
      return;
    }
    setVideo({
      uri: asset.uri,
      name: asset.fileName ?? "smash_clip.mp4",
      type: asset.mimeType ?? "video/mp4",
      durationSec:
        typeof asset.duration === "number" ? asset.duration / 1000 : undefined,
      sizeMb:
        typeof asset.fileSize === "number"
          ? asset.fileSize / (1024 * 1024)
          : undefined,
    });
    setResult(null);
    setStage("idle");
    setErrorMessage(null);
  };

  const recordSmash = async () => {
    const permission = await ImagePicker.requestCameraPermissionsAsync();
    if (!permission.granted) {
      setErrorMessage("Allow camera access to record your badminton smash.");
      return;
    }
    const captured = await ImagePicker.launchCameraAsync({
      mediaTypes: ImagePicker.MediaTypeOptions.Videos,
      videoMaxDuration: 10,
      quality: 0.7,
    });
    if (captured.canceled || !captured.assets?.[0]) return;
    acceptAsset(captured.assets[0]);
  };

  const pickVideo = async () => {
    const permission = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (!permission.granted) {
      setErrorMessage("Allow gallery access to choose a badminton smash clip.");
      return;
    }
    const picked = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ImagePicker.MediaTypeOptions.Videos,
      videoMaxDuration: 10,
      quality: 0.7,
    });
    if (picked.canceled || !picked.assets?.[0]) return;
    acceptAsset(picked.assets[0]);
  };

  const runAnalysis = async () => {
    if (!video) return;
    setStage("uploading");
    setErrorMessage(null);
    try {
      const res = await api.analyze(video, "badminton");
      setResult(res);
      setStage("done");
    } catch (e) {
      setErrorMessage(
        e instanceof ApiError ? e.message : "Couldn't analyze that clip."
      );
      setStage("error");
    }
  };

  const reset = () => {
    setVideo(null);
    setResult(null);
    setStage("idle");
    setErrorMessage(null);
  };

  return (
    <Screen>
      <View style={styles.header}>
        <View style={styles.modePill}>
          <View style={styles.liveDot} />
          <Text style={styles.modeText}>BADMINTON · SMASH</Text>
        </View>
        <Text style={styles.title}>{result ? "Breakdown" : "Capture smash"}</Text>
        <Text style={styles.subtitle}>
          {result
            ? "Contact frame angles vs. demonstration reference."
            : "Record up to 10 seconds or upload a clear smash clip."}
        </Text>
      </View>

      {!result && (
        <>
          <Card strong delay={40} style={styles.captureCard}>
            {video ? (
              <>
                <View style={styles.videoWrap}>
                  <Video
                    source={{ uri: video.uri }}
                    style={styles.video}
                    useNativeControls
                    resizeMode={ResizeMode.CONTAIN}
                    isLooping
                  />
                </View>
                <View style={styles.clipMetaRow}>
                  <Text style={styles.clipName} numberOfLines={1}>
                    {video.name}
                  </Text>
                  <Text style={styles.clipMeta}>
                    {video.durationSec ? `${video.durationSec.toFixed(1)}s` : "Ready"}
                    {video.sizeMb ? ` · ${video.sizeMb.toFixed(1)} MB` : ""}
                  </Text>
                </View>
                <View style={styles.replaceRow}>
                  <Pressable onPress={recordSmash} hitSlop={8}>
                    <Text style={styles.replaceLink}>Re-record</Text>
                  </Pressable>
                  <Text style={styles.replaceSep}>·</Text>
                  <Pressable onPress={pickVideo} hitSlop={8}>
                    <Text style={styles.replaceLink}>Pick another</Text>
                  </Pressable>
                </View>
              </>
            ) : (
              <View style={styles.emptyCapture}>
                <Pressable onPress={recordSmash} style={styles.recordRing}>
                  <View style={styles.recordCore}>
                    <VideoCameraIcon size={28} color={color.accentInk} />
                  </View>
                </Pressable>
                <Text style={styles.captureHeadline}>Tap to record</Text>
                <Text style={styles.captureSub}>Auto-stops at 10 seconds</Text>
              </View>
            )}
          </Card>

          {!video ? (
            <View style={{ gap: space.sm }}>
              <PrimaryButton
                label="Record smash (10s max)"
                onPress={recordSmash}
                icon={<VideoCameraIcon size={18} color={color.accentInk} />}
              />
              <SecondaryButton
                label="Choose from gallery"
                onPress={pickVideo}
                icon={<GalleryIcon size={18} color={color.ink} />}
              />
            </View>
          ) : null}

          {errorMessage ? (
            <ErrorBanner
              message={errorMessage}
              onRetry={video ? runAnalysis : undefined}
            />
          ) : null}

          {video ? (
            stage === "uploading" ? (
              <Card>
                <LoadingState label="Tracking pose & contact frame…" />
              </Card>
            ) : (
              <PrimaryButton label="Analyze smash" onPress={runAnalysis} />
            )
          ) : (
            <View>
              <SectionLabel>FRAME CHECKLIST</SectionLabel>
              <Card delay={100} style={{ gap: space.sm }}>
                {CAPTURE_TIPS.map((tip, idx) => (
                  <View key={tip} style={styles.tipRow}>
                    <Text style={styles.tipIndex}>0{idx + 1}</Text>
                    <Text style={styles.tipText}>{tip}</Text>
                  </View>
                ))}
              </Card>
            </View>
          )}
        </>
      )}

      {result && (
        <View style={{ gap: space.lg }}>
          <AnalysisResultView result={result} />
          <PrimaryButton label="Analyze another smash" onPress={reset} />
        </View>
      )}
    </Screen>
  );
}

const styles = StyleSheet.create({
  header: { gap: 6 },
  modePill: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    alignSelf: "flex-start",
    backgroundColor: color.accentSoft,
    borderWidth: 1,
    borderColor: color.accentBorder,
    borderRadius: radius.pill,
    paddingVertical: 4,
    paddingHorizontal: 10,
    marginBottom: 4,
  },
  liveDot: { width: 6, height: 6, borderRadius: 3, backgroundColor: color.accent },
  modeText: { ...type.label, color: color.accent },
  title: { ...type.hero, color: color.ink },
  subtitle: { ...type.body, color: color.inkMuted },
  captureCard: { padding: space.md + 2 },
  emptyCapture: {
    paddingVertical: space.xl + 6,
    alignItems: "center",
    justifyContent: "center",
    gap: space.sm,
  },
  recordRing: {
    width: 96,
    height: 96,
    borderRadius: radius.pill,
    borderWidth: 1.5,
    borderColor: color.accentBorder,
    backgroundColor: color.accentSoft,
    alignItems: "center",
    justifyContent: "center",
    marginBottom: space.xs,
  },
  recordCore: {
    width: 68,
    height: 68,
    borderRadius: radius.pill,
    backgroundColor: color.accent,
    alignItems: "center",
    justifyContent: "center",
    shadowColor: color.accent,
    shadowOffset: { width: 0, height: 6 },
    shadowOpacity: 0.35,
    shadowRadius: 16,
    elevation: 8,
  },
  captureHeadline: { ...type.h2, color: color.ink },
  captureSub: { ...type.small, color: color.inkMuted },
  videoWrap: { borderRadius: radius.md, overflow: "hidden", backgroundColor: "#000" },
  video: { width: "100%", height: 260 },
  clipMetaRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    paddingTop: space.xs,
    gap: space.sm,
  },
  clipName: { ...type.smallMedium, color: color.ink, flex: 1 },
  clipMeta: { ...type.small, color: color.accent, fontVariant: ["tabular-nums"] },
  replaceRow: {
    flexDirection: "row",
    justifyContent: "center",
    alignItems: "center",
    gap: space.sm,
    paddingTop: 2,
  },
  replaceLink: { ...type.smallMedium, color: color.inkMuted },
  replaceSep: { ...type.small, color: color.inkFaint },
  tipRow: { flexDirection: "row", alignItems: "center", gap: space.md },
  tipIndex: { ...type.label, color: color.accent, fontVariant: ["tabular-nums"], width: 20 },
  tipText: { ...type.body, color: color.inkMuted, flex: 1 },
});

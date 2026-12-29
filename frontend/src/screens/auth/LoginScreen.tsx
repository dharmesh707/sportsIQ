import React, { useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import { NativeStackScreenProps } from "@react-navigation/native-stack";
import { AuthStackParamList } from "@/navigation/types";
import {
  Screen,
  Card,
  PrimaryButton,
  SecondaryButton,
  FieldLabel,
  TextField,
} from "@/components/Primitives";
import { ErrorBanner } from "@/components/ErrorBanner";
import { useAuth } from "@/context/AuthContext";
import { color, radius, space, type } from "@/theme/tokens";

type Props = NativeStackScreenProps<AuthStackParamList, "Login">;

export default function LoginScreen({ navigation }: Props) {
  const { login, error, clearError } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const canSubmit = email.trim().length > 3 && password.length >= 6;

  const onSubmit = async () => {
    clearError();
    setSubmitting(true);
    try {
      await login(email.trim(), password);
    } catch {
      // error surfaced via context.error
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Screen>
      <View style={styles.header}>
        <View style={styles.brandMark}>
          <View style={styles.brandDot} />
          <Text style={styles.brandTag}>SPORTSIQ</Text>
        </View>
        <Text style={styles.wordmark}>Precision{"\n"}in every smash.</Text>
        <Text style={styles.tagline}>
          Record a 10-second clip. Measure contact angles. Fix one thing at a time.
        </Text>
      </View>

      {error ? <ErrorBanner message={error} /> : null}

      <Card strong delay={60} style={styles.form}>
        <View style={styles.field}>
          <FieldLabel>EMAIL</FieldLabel>
          <TextField
            value={email}
            onChangeText={setEmail}
            autoCapitalize="none"
            keyboardType="email-address"
            placeholder="you@example.com"
            autoComplete="email"
          />
        </View>
        <View style={styles.field}>
          <FieldLabel>PASSWORD</FieldLabel>
          <TextField
            value={password}
            onChangeText={setPassword}
            secureTextEntry
            placeholder="••••••••"
            autoComplete="password"
          />
        </View>
        <View style={{ marginTop: space.xs }}>
          <PrimaryButton
            label="Sign in"
            onPress={onSubmit}
            loading={submitting}
            disabled={!canSubmit}
          />
        </View>
      </Card>

      <SecondaryButton
        label="Create an account"
        onPress={() => navigation.navigate("Register")}
      />
    </Screen>
  );
}

const styles = StyleSheet.create({
  header: { marginTop: space.xl, marginBottom: space.sm, gap: space.sm },
  brandMark: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    alignSelf: "flex-start",
    backgroundColor: color.accentSoft,
    borderWidth: 1,
    borderColor: color.accentBorder,
    borderRadius: radius.pill,
    paddingVertical: 5,
    paddingHorizontal: 12,
    marginBottom: space.sm,
  },
  brandDot: { width: 6, height: 6, borderRadius: 3, backgroundColor: color.accent },
  brandTag: { ...type.label, color: color.accent },
  wordmark: { ...type.hero, color: color.ink },
  tagline: { ...type.body, color: color.inkMuted },
  form: { gap: space.md + 2 },
  field: { gap: space.xs + 2 },
});

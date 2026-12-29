import React from "react";
import { Platform, StyleSheet, View } from "react-native";
import { NavigationContainer, DefaultTheme } from "@react-navigation/native";
import { createNativeStackNavigator } from "@react-navigation/native-stack";
import { createBottomTabNavigator } from "@react-navigation/bottom-tabs";
import { useAuth } from "@/context/AuthContext";
import { color, radius } from "@/theme/tokens";
import { LoadingState } from "@/components/LoadingState";
import { AmbientBackdrop } from "@/components/AmbientBackdrop";
import {
  CaptureIcon,
  HistoryIcon,
  HomeIcon,
  TrendIcon,
  UserIcon,
} from "@/components/Icons";
import { AuthStackParamList, MainTabParamList, RootStackParamList } from "@/navigation/types";

import LoginScreen from "@/screens/auth/LoginScreen";
import RegisterScreen from "@/screens/auth/RegisterScreen";
import DashboardScreen from "@/screens/DashboardScreen";
import AnalyzeScreen from "@/screens/AnalyzeScreen";
import HistoryScreen from "@/screens/HistoryScreen";
import ProgressScreen from "@/screens/ProgressScreen";
import ProfileScreen from "@/screens/ProfileScreen";
import AnalysisDetailScreen from "@/screens/AnalysisDetailScreen";

const AuthStack = createNativeStackNavigator<AuthStackParamList>();
const RootStack = createNativeStackNavigator<RootStackParamList>();
const Tab = createBottomTabNavigator<MainTabParamList>();

function renderTabIcon(routeName: keyof MainTabParamList, focused: boolean) {
  const tint = focused ? color.accent : color.inkFaint;
  let icon: React.ReactNode;
  switch (routeName) {
    case "DashboardTab":
      icon = <HomeIcon size={20} color={tint} />;
      break;
    case "AnalyzeTab":
      icon = (
        <View style={[styles.captureHalo, focused && styles.captureHaloActive]}>
          <CaptureIcon size={22} color={focused ? color.accentInk : color.ink} />
        </View>
      );
      break;
    case "HistoryTab":
      icon = <HistoryIcon size={20} color={tint} />;
      break;
    case "ProgressTab":
      icon = <TrendIcon size={20} color={tint} />;
      break;
    case "ProfileTab":
      icon = <UserIcon size={20} color={tint} />;
      break;
  }

  return (
    <View style={styles.iconWrap}>
      {icon}
      {focused && routeName !== "AnalyzeTab" ? <View style={styles.activeDot} /> : null}
    </View>
  );
}

function MainTabs() {
  return (
    <Tab.Navigator
      screenOptions={({ route }) => ({
        headerShown: false,
        tabBarShowLabel: true,
        tabBarActiveTintColor: color.accent,
        tabBarInactiveTintColor: color.inkFaint,
        tabBarStyle: styles.tabBar,
        tabBarItemStyle: styles.tabItem,
        tabBarLabelStyle: styles.tabLabel,
        tabBarIcon: ({ focused }) => renderTabIcon(route.name, focused),
      })}
    >
      <Tab.Screen name="DashboardTab" component={DashboardScreen} options={{ title: "Home" }} />
      <Tab.Screen name="HistoryTab" component={HistoryScreen} options={{ title: "History" }} />
      <Tab.Screen name="AnalyzeTab" component={AnalyzeScreen} options={{ title: "Smash" }} />
      <Tab.Screen name="ProgressTab" component={ProgressScreen} options={{ title: "Progress" }} />
      <Tab.Screen name="ProfileTab" component={ProfileScreen} options={{ title: "Profile" }} />
    </Tab.Navigator>
  );
}

function AuthNavigator() {
  return (
    <AuthStack.Navigator screenOptions={{ headerShown: false, animation: "fade" }}>
      <AuthStack.Screen name="Login" component={LoginScreen} />
      <AuthStack.Screen name="Register" component={RegisterScreen} />
    </AuthStack.Navigator>
  );
}

const navTheme = {
  ...DefaultTheme,
  colors: {
    ...DefaultTheme.colors,
    background: color.bg,
    card: color.bgElevated,
    text: color.ink,
    border: color.line,
    primary: color.accent,
  },
};

export function RootNavigator() {
  const { status } = useAuth();

  if (status === "loading") {
    return (
      <View style={styles.loadingRoot}>
        <AmbientBackdrop />
        <LoadingState label="Warming up…" />
      </View>
    );
  }

  return (
    <NavigationContainer theme={navTheme}>
      {status === "signedOut" ? (
        <AuthNavigator />
      ) : (
        <RootStack.Navigator screenOptions={{ headerShown: false }}>
          <RootStack.Screen name="Main" component={MainTabs} />
          <RootStack.Screen
            name="AnalysisDetail"
            component={AnalysisDetailScreen}
            options={{
              headerShown: true,
              title: "Session",
              headerStyle: { backgroundColor: color.bgMid },
              headerTintColor: color.ink,
              headerTitleStyle: { fontFamily: "SpaceGrotesk_500Medium", fontSize: 17 },
              headerShadowVisible: false,
            }}
          />
        </RootStack.Navigator>
      )}
    </NavigationContainer>
  );
}

const styles = StyleSheet.create({
  loadingRoot: {
    flex: 1,
    backgroundColor: color.bg,
    alignItems: "center",
    justifyContent: "center",
  },
  tabBar: {
    position: "absolute",
    left: 14,
    right: 14,
    bottom: Platform.OS === "ios" ? 22 : 14,
    height: 68,
    paddingTop: 8,
    paddingBottom: 10,
    borderRadius: radius.xl,
    backgroundColor: color.glassDark,
    borderTopWidth: 1,
    borderWidth: 1,
    borderColor: color.glassBorder,
    borderTopColor: color.glassHighlight,
    shadowColor: "#000",
    shadowOffset: { width: 0, height: 12 },
    shadowOpacity: 0.45,
    shadowRadius: 24,
    elevation: 16,
  },
  tabItem: { gap: 2 },
  tabLabel: {
    fontSize: 10,
    fontFamily: "Inter_500Medium",
    letterSpacing: 0.2,
  },
  iconWrap: { alignItems: "center", justifyContent: "center", height: 28 },
  activeDot: {
    width: 4,
    height: 4,
    borderRadius: 2,
    backgroundColor: color.accent,
    marginTop: 3,
  },
  captureHalo: {
    width: 38,
    height: 38,
    borderRadius: radius.pill,
    backgroundColor: color.glassStrong,
    borderWidth: 1,
    borderColor: color.glassHighlight,
    alignItems: "center",
    justifyContent: "center",
    marginTop: -6,
  },
  captureHaloActive: {
    backgroundColor: color.accent,
    borderColor: color.accent,
  },
});

// screens/ProfileScreen.js
import React, { useState, useEffect } from "react";
import { View, Text, TextInput, Button, Alert } from "react-native";

const API_URL = "http://localhost:8000";

export default function ProfileScreen() {
  const [profile, setProfile] = useState({
    soil_ph: "",
    crops: "",
    language: "English",
  });

  useEffect(() => {
    fetch(`${API_URL}/profile?userId=demo`)
      .then((res) => res.json())
      .then(setProfile)
      .catch(console.error);
  }, []);

  const saveProfile = async () => {
    const res = await fetch(`${API_URL}/profile`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ userId: "demo", ...profile }),
    });
    if (res.ok) Alert.alert("Saved", "Profile updated successfully");
  };

  return (
    <View style={{ padding: 20 }}>
      <Text>Soil pH</Text>
      <TextInput
        value={profile.soil_ph}
        onChangeText={(val) => setProfile({ ...profile, soil_ph: val })}
        style={{ borderBottomWidth: 1, marginBottom: 10 }}
      />
      <Text>Preferred Crops</Text>
      <TextInput
        value={profile.crops}
        onChangeText={(val) => setProfile({ ...profile, crops: val })}
        style={{ borderBottomWidth: 1, marginBottom: 10 }}
      />
      <Text>Language</Text>
      <TextInput
        value={profile.language}
        onChangeText={(val) => setProfile({ ...profile, language: val })}
        style={{ borderBottomWidth: 1, marginBottom: 10 }}
      />
      <Button title="Save Profile" onPress={saveProfile} />
    </View>
  );
}

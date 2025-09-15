// screens/ChatScreen.js
import React, { useState } from "react";
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  FlatList,
  Alert,
} from "react-native";
import { Ionicons } from "@expo/vector-icons";
import * as DocumentPicker from "expo-document-picker";

const API_URL = "http://localhost:8000"; // replace with backend host

export default function ChatScreen() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [recording, setRecording] = useState(null);

  // Send text query
  const sendMessage = async (query) => {
    if (!query) return;
    const userMsg = { sender: "user", text: query };
    setMessages((prev) => [...prev, userMsg]);

    const res = await fetch(`${API_URL}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query, userId: "demo" }),
    });
    const data = await res.json();

    const botMsg = {
      sender: "bot",
      text: data.answer,
      citations: data.citations,
    };
    setMessages((prev) => [...prev, botMsg]);
  };

  // Handle text input
  const handleSend = () => {
    sendMessage(input);
    setInput("");
  };

  // Pick audio file (for demo, later use expo-av to record)
  const handleVoice = async () => {
    let result = await DocumentPicker.getDocumentAsync({
      type: "audio/*",
    });
    if (result.type === "success") {
      const formData = new FormData();
      formData.append("file", {
        uri: result.uri,
        name: "voice.wav",
        type: "audio/wav",
      });

      const res = await fetch(`${API_URL}/voice/transcribe`, {
        method: "POST",
        body: formData,
      });
      const data = await res.json();

      Alert.alert(
        "Confirm transcript",
        data.transcript,
        [
          { text: "Retry", style: "cancel" },
          { text: "Send", onPress: () => sendMessage(data.transcript) },
        ]
      );
    }
  };

  return (
    <View style={{ flex: 1, padding: 10 }}>
      {/* Chat messages */}
      <FlatList
        data={messages}
        renderItem={({ item }) => (
          <View
            style={{
              alignSelf: item.sender === "user" ? "flex-end" : "flex-start",
              backgroundColor: item.sender === "user" ? "#d1f5d3" : "#f1f1f1",
              padding: 10,
              marginVertical: 5,
              borderRadius: 10,
              maxWidth: "80%",
            }}
          >
            <Text>{item.text}</Text>
            {item.citations && (
              <Text style={{ fontSize: 10, color: "gray", marginTop: 4 }}>
                Sources: {item.citations.join(", ")}
              </Text>
            )}
          </View>
        )}
        keyExtractor={(_, i) => i.toString()}
      />

      {/* Input bar */}
      <View
        style={{
          flexDirection: "row",
          alignItems: "center",
          borderTopWidth: 1,
          borderColor: "#ccc",
          padding: 5,
        }}
      >
        <TextInput
          style={{ flex: 1, padding: 10 }}
          value={input}
          onChangeText={setInput}
          placeholder="Ask about crops, prices..."
        />
        <TouchableOpacity onPress={handleSend}>
          <Ionicons name="send" size={24} color="green" />
        </TouchableOpacity>
        <TouchableOpacity onPress={handleVoice}>
          <Ionicons
            name="mic"
            size={24}
            color="green"
            style={{ marginLeft: 10 }}
          />
        </TouchableOpacity>
      </View>
    </View>
  );
}

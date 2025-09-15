// mobile/src/components/ChatBubble.js
import React from "react";
import { View, Text, StyleSheet } from "react-native";

export default function ChatBubble({ role="assistant", text, sources=[] }) {
  const isUser = role === "user";
  return (
    <View style={[styles.container, isUser ? styles.user : styles.assistant]}>
      <Text style={styles.text}>{text}</Text>
      {sources && sources.length > 0 && (
        <View style={styles.sources}>
          {sources.map((s, i) => (
            <Text key={i} style={styles.sourceText}>• {s.source_url || s}</Text>
          ))}
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    marginVertical: 6,
    marginHorizontal: 12,
    padding: 12,
    borderRadius: 12,
    maxWidth: "85%",
  },
  user: { backgroundColor: "#E0F7FA", alignSelf: "flex-end" },
  assistant: { backgroundColor: "#FFF", alignSelf: "flex-start" },
  text: { fontSize: 15 },
  sources: { marginTop: 8, borderTopWidth: 0.5, borderColor: "#eee", paddingTop: 6 },
  sourceText: { fontSize: 11, color: "#444" }
});


















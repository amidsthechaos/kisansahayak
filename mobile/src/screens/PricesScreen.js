// screens/PricesScreen.js
import React, { useEffect, useState } from "react";
import { View, Text, FlatList, StyleSheet } from "react-native";

const API_URL = "http://localhost:8000";

export default function PricesScreen() {
  const [prices, setPrices] = useState([]);

  useEffect(() => {
    fetch(`${API_URL}/prices?location=Delhi`)
      .then((res) => res.json())
      .then(setPrices)
      .catch(console.error);
  }, []);

  return (
    <FlatList
      data={prices}
      renderItem={({ item }) => (
        <View style={styles.card}>
          <Text style={styles.crop}>{item.crop_name}</Text>
          <Text>₹{item.price}/quintal</Text>
          <Text style={styles.source}>
            {item.source} ({new Date(item.timestamp).toLocaleDateString()})
          </Text>
        </View>
      )}
      keyExtractor={(_, i) => i.toString()}
    />
  );
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: "#fff",
    margin: 10,
    padding: 15,
    borderRadius: 10,
    elevation: 2,
  },
  crop: { fontSize: 18, fontWeight: "bold" },
  source: { fontSize: 12, color: "gray", marginTop: 5 },
});

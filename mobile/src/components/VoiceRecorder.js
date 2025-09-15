// mobile/src/components/VoiceRecorder.js
import React, { useState, useRef } from "react";
import { View, Button, Text, Modal, TouchableOpacity, ActivityIndicator } from "react-native";
import { Audio } from "expo-av";
import * as FileSystem from "expo-file-system";
import * as Sharing from "expo-sharing";
import { uploadAudioForTranscription } from "../api";

export default function VoiceRecorder({ userId, onConfirmTranscript }) {
  const [recording, setRecording] = useState(null);
  const [isUploading, setUploading] = useState(false);
  const [transcript, setTranscript] = useState(null);
  const [modalVisible, setModalVisible] = useState(false);

  async function startRecording() {
    try {
      const { status } = await Audio.requestPermissionsAsync();
      if (status !== "granted") throw new Error("Microphone permission denied");
      await Audio.setAudioModeAsync({ allowsRecordingIOS: true, playsInSilentModeIOS: true });
      const rec = new Audio.Recording();
      await rec.prepareToRecordAsync(Audio.RECORDING_OPTIONS_PRESET_HIGH_QUALITY);
      await rec.startAsync();
      setRecording(rec);
    } catch (e) {
      console.error(e);
    }
  }

  async function stopRecordingAndUpload() {
    try {
      await recording.stopAndUnloadAsync();
      const uri = recording.getURI();
      setRecording(null);
      setUploading(true);
      // Convert if needed (we keep as wav in recording options)
      const resp = await uploadAudioForTranscription(uri, "voice.wav", userId);
      setUploading(false);
      setTranscript(resp.transcript || "");
      setModalVisible(true);
    } catch (e) {
      console.error("Transcription failed", e);
      setUploading(false);
    }
  }

  function onRetry() {
    setModalVisible(false);
    setTranscript(null);
  }

  function onConfirm() {
    setModalVisible(false);
    if (onConfirmTranscript && transcript) onConfirmTranscript({ transcript });
    setTranscript(null);
  }

  return (
    <View>
      {!recording ? (
        <Button title="Record Voice" onPress={startRecording} />
      ) : (
        <Button title="Stop & Transcribe" onPress={stopRecordingAndUpload} />
      )}
      {isUploading && <ActivityIndicator size="small" />}
      <Modal visible={modalVisible} animationType="slide">
        <View style={{ padding: 20 }}>
          <Text style={{ fontWeight: "bold", marginBottom: 10 }}>Transcript (please confirm)</Text>
          <Text style={{ marginBottom: 20 }}>{transcript}</Text>
          <View style={{ flexDirection: "row", justifyContent: "space-around" }}>
            <Button title="Retry" onPress={onRetry} />
            <Button title="Confirm" onPress={onConfirm} />
          </View>
        </View>
      </Modal>
    </View>
  );
}

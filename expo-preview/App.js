// Expo Go viewer for Pirate Fit.
// Pirate Fit itself is the web app in ../www. Serve that folder on port 8080 from this PC
// (python -m http.server 8080 --bind 0.0.0.0 --directory ../www) and this app shows it full screen.
// The PC's address is taken from the Expo dev server, so the phone loads http://<same PC>:8080/.
import { useRef, useState } from 'react';
import { StyleSheet, Text, View, Pressable, ActivityIndicator } from 'react-native';
import { StatusBar } from 'expo-status-bar';
import { WebView } from 'react-native-webview';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';
import Constants from 'expo-constants';

const WEB_PORT = 8080;
const host = (Constants.expoConfig?.hostUri || '').split(':')[0] || '192.168.111.157';
const URL = `http://${host}:${WEB_PORT}/`;

export default function App() {
  const web = useRef(null);
  const [failed, setFailed] = useState(false);
  return (
    <SafeAreaProvider>
      <SafeAreaView style={styles.root} edges={['top', 'bottom']}>
        <StatusBar style="light" />
        {failed ? (
          <View style={styles.err}>
            <Text style={styles.errT}>Can't reach Pirate Fit</Text>
            <Text style={styles.errS}>{URL}</Text>
            <Text style={styles.errS}>Is the web server running on the PC, and is the phone on the same Wi-Fi?</Text>
            <Pressable style={styles.btn} onPress={() => { setFailed(false); web.current?.reload(); }}>
              <Text style={styles.btnT}>Try again</Text>
            </Pressable>
          </View>
        ) : (
          <WebView
            ref={web}
            source={{ uri: URL }}
            style={styles.root}
            domStorageEnabled
            javaScriptEnabled
            mediaPlaybackRequiresUserAction={false}
            cacheEnabled={false}
            startInLoadingState
            renderLoading={() => <ActivityIndicator style={StyleSheet.absoluteFill} color="#d9a441" size="large" />}
            onError={() => setFailed(true)}
            onHttpError={() => setFailed(true)}
          />
        )}
      </SafeAreaView>
    </SafeAreaProvider>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: '#0b1d30' },
  err: { flex: 1, alignItems: 'center', justifyContent: 'center', padding: 24, gap: 10 },
  errT: { color: '#f3e2b8', fontSize: 22, fontWeight: '700' },
  errS: { color: '#b7c2cc', fontSize: 15, textAlign: 'center' },
  btn: { marginTop: 12, backgroundColor: '#a8321f', borderColor: '#d9a441', borderWidth: 2, borderRadius: 10, paddingHorizontal: 22, paddingVertical: 12 },
  btnT: { color: '#f3e2b8', fontSize: 17, fontWeight: '700' },
});

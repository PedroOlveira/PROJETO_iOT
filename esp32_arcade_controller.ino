/*
 * ESP32 ARCADE CONTROLLER
 *
 * - Cria AP: SSID ESP32-ARCADE-AP / senha 12345678
 * - Abre TCP server porta 5005
 * - Envia linhas JSON com estado do joystick + botão:
 *   {"jx":-1|0|1,"jy":-1|0|1,"btn":0|1}
 *
 *  jx/jy são direções discretas:
 *    -1 = esquerda/cima
 *     0 = neutro
 *     1 = direita/baixo
 */

#include <WiFi.h>

// ---------- CONFIG WIFI ----------
const char* WIFI_SSID = "ESP32-ARCADE-AP";
const char* WIFI_PASS = "12345678";
WiFiServer server(5005);
WiFiClient client;

// ---------- JOYSTICK ----------
#define VRX 34
#define VRY 35
#define SW  32

// thresholds para discretizar o analógico
const int LOW_T  = 1400;
const int HIGH_T = 2700;

unsigned long lastSend = 0;
const unsigned long SEND_INTERVAL_MS = 30; // ~33 Hz

static inline int axisToDir(int raw) {
  if (raw < LOW_T)  return -1;
  if (raw > HIGH_T) return  1;
  return 0;
}

void setup() {
  Serial.begin(115200);
  delay(200);
  Serial.println("\n[ESP32] Iniciando ARCADE CONTROLLER via WiFi");

  pinMode(VRX, INPUT);
  pinMode(VRY, INPUT);
  pinMode(SW,  INPUT_PULLUP);

  WiFi.mode(WIFI_AP);
  WiFi.softAP(WIFI_SSID, WIFI_PASS);
  Serial.print("[WiFi] AP: "); Serial.println(WIFI_SSID);
  Serial.print("[WiFi] IP: "); Serial.println(WiFi.softAPIP());

  server.begin();
}

void loop() {
  // aceitar cliente
  if (!client || !client.connected()) {
    client = server.available();
    if (client) {
      Serial.println("[TCP] Cliente conectado!");
      client.setNoDelay(true);
    }
  }

  // ignoramos dados vindos do PC (não precisamos)

  // enviar estado periodicamente
  unsigned long now = millis();
  if (client && client.connected() && (now - lastSend >= SEND_INTERVAL_MS)) {
    lastSend = now;

    int rawX = analogRead(VRX);
    int rawY = analogRead(VRY);
    int btnRaw = digitalRead(SW);

    int jx = axisToDir(rawX);
    int jy = axisToDir(rawY);
    int btn = (btnRaw == LOW) ? 1 : 0;

    char buf[64];
    snprintf(buf, sizeof(buf),
             "{\"jx\":%d,\"jy\":%d,\"btn\":%d}\n",
             jx, jy, btn);
    client.print(buf);

    static unsigned long lastLog = 0;
    if (now - lastLog > 1000) {
      lastLog = now;
      Serial.printf("[JOY] rawX=%d rawY=%d jx=%d jy=%d btn=%d cli=%d\n",
        rawX, rawY, jx, jy, btn, client.connected());
    }
  }
}

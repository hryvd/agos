/*
 * Batangan Grid v3.0 — Kapatagan "Eye" Add-On (Switched AI-Thinker ESP32-CAM)
 * Target Board: AI-Thinker ESP32-CAM (OV2640 + PSRAM)
 *
 * Operation:
 *   - Powered ONLY when the 38-pin Kapatagan main board raises GPIO25 (SW_5V HIGH).
 *   - Immediately forces GPIO4 onboard Flash LED LOW (privacy & battery guardrail).
 *   - Initializes OV2640 at SVGA (800x600) or VGA fallback (< 64 KB JPEG target).
 *   - Discards 3 warm-up frames so auto-exposure/white-balance settle cleanly.
 *   - Joins "BatanganGrid-Demo" (Channel 6, static IP 192.168.4.20) in ~1-2 s.
 *   - Streams multipart/form-data JPEG via POST http://192.168.4.1/api/cam/upload
 *     (retries once on socket/HTTP error), then enters deep sleep while SW_5V cuts to 0 mA.
 *
 * Wiring:
 *   ONLY 2 wires to 7x9 cm Perfboard J7 (backed by 470 uF 10 V + 100 nF caps):
 *     - J7 Pin 1 (SW_5V) -> ESP32-CAM 5V pin
 *     - J7 Pin 2 (GND)   -> ESP32-CAM GND pin
 *   (Zero signal wires to ESP32-CAM!)
 */

#include <Arduino.h>
#include <WiFi.h>
#include "esp_camera.h"
#include "driver/gpio.h"

// ============================================================================
// 1. AI-Thinker ESP32-CAM OV2640 Pin Map
// ============================================================================
#define PWDN_GPIO_NUM     32
#define RESET_GPIO_NUM    -1
#define XCLK_GPIO_NUM      0
#define SIOD_GPIO_NUM     26
#define SIOC_GPIO_NUM     27

#define Y9_GPIO_NUM       35
#define Y8_GPIO_NUM       34
#define Y7_GPIO_NUM       39
#define Y6_GPIO_NUM       36
#define Y5_GPIO_NUM       21
#define Y4_GPIO_NUM       19
#define Y3_GPIO_NUM       18
#define Y2_GPIO_NUM        5
#define VSYNC_GPIO_NUM    25
#define HREF_GPIO_NUM     23
#define PCLK_GPIO_NUM     22

constexpr uint8_t PIN_FLASH_LED = 4;   // Privacy guardrail: keep OFF at all times

// ============================================================================
// 2. Network & Upload Constants (Must match kapatagan_main_38pin.ino)
// ============================================================================
constexpr char     WIFI_SSID[]          = "BatanganGrid-Demo";
constexpr char     WIFI_PASS[]          = "batangan2026";
constexpr uint8_t  WIFI_CHANNEL         = 6;
constexpr char     UPLOAD_HOST[]        = "192.168.4.1";
constexpr uint16_t UPLOAD_PORT          = 80;
constexpr char     UPLOAD_PATH[]        = "/api/cam/upload";
constexpr size_t   MAX_SAFE_JPEG_BYTES  = 64000;  // Fits comfortably inside main MCU 64 KB buffer

// ============================================================================
// 3. Camera Initialization & Snapshot Capture
// ============================================================================
template <typename T>
auto setSccbPins(T& cfg, int sda, int scl, int) -> decltype(cfg.pin_sccb_sda = sda, void()) {
  cfg.pin_sccb_sda = sda;
  cfg.pin_sccb_scl = scl;
}
template <typename T>
void setSccbPins(T& cfg, int sda, int scl, long) {
  cfg.pin_sscb_sda = sda;
  cfg.pin_sscb_scl = scl;
}

bool initCamera() {
  camera_config_t config = {};
  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer   = LEDC_TIMER_0;
  config.pin_d0       = Y2_GPIO_NUM;
  config.pin_d1       = Y3_GPIO_NUM;
  config.pin_d2       = Y4_GPIO_NUM;
  config.pin_d3       = Y5_GPIO_NUM;
  config.pin_d4       = Y6_GPIO_NUM;
  config.pin_d5       = Y7_GPIO_NUM;
  config.pin_d6       = Y8_GPIO_NUM;
  config.pin_d7       = Y9_GPIO_NUM;
  config.pin_xclk     = XCLK_GPIO_NUM;
  config.pin_pclk     = PCLK_GPIO_NUM;
  config.pin_vsync    = VSYNC_GPIO_NUM;
  config.pin_href     = HREF_GPIO_NUM;
  setSccbPins(config, SIOD_GPIO_NUM, SIOC_GPIO_NUM, 0);
  config.pin_pwdn     = PWDN_GPIO_NUM;
  config.pin_reset    = RESET_GPIO_NUM;
  config.xclk_freq_hz = 20000000;
  config.pixel_format = PIXFORMAT_JPEG;

  if (psramFound()) {
    config.frame_size   = FRAMESIZE_SVGA;  // 800x600
    config.jpeg_quality = 14;
    config.fb_count     = 2;
  } else {
    config.frame_size   = FRAMESIZE_VGA;   // 640x480 DRAM fallback
    config.jpeg_quality = 16;
    config.fb_count     = 1;
  }

  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    Serial.printf("[CAM-ERR] esp_camera_init failed: 0x%x\n", err);
    return false;
  }

  // Discard initial 3 frames for stable AEC/AWB exposure on river scale strip
  for (int i = 0; i < 3; ++i) {
    camera_fb_t* warm = esp_camera_fb_get();
    if (warm) esp_camera_fb_return(warm);
    delay(120);
  }
  return true;
}

camera_fb_t* captureBoundedJpeg() {
  camera_fb_t* fb = esp_camera_fb_get();
  if (!fb) return nullptr;

  if (fb->len > MAX_SAFE_JPEG_BYTES) {
    Serial.printf("[CAM] Frame too large (%u B), stepping quality down...\n",
                  static_cast<unsigned>(fb->len));
    esp_camera_fb_return(fb);
    sensor_t* s = esp_camera_sensor_get();
    if (s) {
      s->set_framesize(s, FRAMESIZE_VGA);
      s->set_quality(s, 20);
    }
    delay(80);
    fb = esp_camera_fb_get();
  }
  return fb;
}

// ============================================================================
// 4. Fast SoftAP Join & Multipart JPEG Upload
// ============================================================================
bool connectToKapataganAp(unsigned long timeoutMs = 10000UL) {
  WiFi.mode(WIFI_STA);
  WiFi.persistent(false);
  WiFi.setSleep(false);
  WiFi.config(IPAddress(192, 168, 4, 20),
              IPAddress(192, 168, 4, 1),
              IPAddress(255, 255, 255, 0));
  WiFi.begin(WIFI_SSID, WIFI_PASS, WIFI_CHANNEL);

  unsigned long t0 = millis();
  while (WiFi.status() != WL_CONNECTED && (millis() - t0) < timeoutMs) {
    delay(100);
  }
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("[WIFI-ERR] Timed out joining BatanganGrid-Demo.");
    return false;
  }
  Serial.printf("[WIFI] Joined %s in %lu ms (IP %s)\n",
                WIFI_SSID, millis() - t0, WiFi.localIP().toString().c_str());
  return true;
}

bool uploadJpegMultipart(const uint8_t* buf, size_t len) {
  static const char BOUNDARY[] = "----BatanganCamBoundary7f2a";
  String head =
      "--" + String(BOUNDARY) + "\r\n"
      "Content-Disposition: form-data; name=\"file\"; filename=\"eye_snap.jpg\"\r\n"
      "Content-Type: image/jpeg\r\n\r\n";
  String tail = "\r\n--" + String(BOUNDARY) + "--\r\n";

  size_t totalLen = head.length() + len + tail.length();

  WiFiClient client;
  client.setTimeout(6000);
  if (!client.connect(UPLOAD_HOST, UPLOAD_PORT)) {
    Serial.println("[HTTP-ERR] Failed to connect to 192.168.4.1:80");
    return false;
  }

  client.printf(
      "POST %s HTTP/1.1\r\n"
      "Host: %s\r\n"
      "Content-Type: multipart/form-data; boundary=%s\r\n"
      "Content-Length: %u\r\n"
      "Connection: close\r\n\r\n",
      UPLOAD_PATH, UPLOAD_HOST, BOUNDARY, static_cast<unsigned>(totalLen));
  client.print(head);

  size_t sent = 0;
  while (sent < len && client.connected()) {
    size_t chunk = min(static_cast<size_t>(2048), len - sent);
    size_t wrote = client.write(buf + sent, chunk);
    if (wrote == 0) break;
    sent += wrote;
  }
  client.print(tail);
  client.flush();

  if (sent != len) {
    Serial.printf("[HTTP-ERR] Partial JPEG write (%u/%u B)\n",
                  static_cast<unsigned>(sent), static_cast<unsigned>(len));
    client.stop();
    return false;
  }

  unsigned long t0 = millis();
  while (!client.available() && (millis() - t0) < 4000UL) {
    delay(20);
  }
  String statusLine = client.readStringUntil('\n');
  statusLine.trim();
  client.stop();

  Serial.printf("[HTTP] Upload (%u B) -> %s\n", static_cast<unsigned>(len), statusLine.c_str());
  return statusLine.indexOf("200") >= 0;
}

[[noreturn]] void enterSafeDeepSleep() {
  Serial.println("[PWR] Holding GPIO4 Flash LED LOW and entering deep sleep...");
  Serial.flush();
  digitalWrite(PIN_FLASH_LED, LOW);
  gpio_hold_en(GPIO_NUM_4);
  gpio_deep_sleep_hold_en();
  WiFi.disconnect(true);
  WiFi.mode(WIFI_OFF);
  esp_deep_sleep_start();
  while (true) { delay(1000); }
}

// ============================================================================
// 5. Boot -> Capture -> Upload -> Deep Sleep
// ============================================================================
void setup() {
  // Enforce flash LED OFF as the very first hardware instruction
  pinMode(PIN_FLASH_LED, OUTPUT);
  digitalWrite(PIN_FLASH_LED, LOW);
  gpio_hold_dis(GPIO_NUM_4);

  Serial.begin(115200);
  delay(80);
  Serial.println("\n=== Batangan Grid v3.0 — Eye ESP32-CAM Wake Shot ===");

  if (!initCamera()) {
    enterSafeDeepSleep();
  }

  camera_fb_t* fb = captureBoundedJpeg();
  if (!fb) {
    Serial.println("[CAM-ERR] Failed to grab camera frame.");
    enterSafeDeepSleep();
  }

  bool ok = false;
  if (connectToKapataganAp()) {
    ok = uploadJpegMultipart(fb->buf, fb->len);
    if (!ok) {
      delay(300);
      Serial.println("[HTTP] Retrying JPEG upload once...");
      ok = uploadJpegMultipart(fb->buf, fb->len);
    }
  }

  esp_camera_fb_return(fb);
  Serial.printf("[DONE] Cycle %s.\n", ok ? "SUCCEEDED" : "FAILED");
  enterSafeDeepSleep();
}

void loop() {
  // Never reached; setup() handles one snapshot cycle per SW_5V power-up.
}

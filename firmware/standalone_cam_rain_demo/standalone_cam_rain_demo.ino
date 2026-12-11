/*
 * Batangan Grid v3.0 — Option B: Standalone Single-Board ESP32-CAM Bench Node
 * Target Board: AI-Thinker ESP32-CAM (OV2640 + PSRAM) ONLY
 *
 * CAPABILITIES & SCOPE LIMITATION:
 *   Runs 2x TCRT5000 tipping-bucket rain proximity sensors + AJ-SR04M waterproof
 *   ultrasonic river gauge + OV2640 snapshot camera + BatanganGrid-Demo SoftAP
 *   on a single AI-Thinker ESP32-CAM (microSD card slot MUST be left empty).
 *   Still NOT supported in Option B: BMP280 I2C, VBAT ADC1, or 0 mA switched CAM
 *   (all hardware I2C & ADC1 pins are used internally by OV2640 + PSRAM).
 *   For the full dual-BMP280 + VBAT + 0 mA switched Eye CAM build, use Option A:
 *     - firmware/kapatagan_main_38pin/kapatagan_main_38pin.ino (38-pin ESP32)
 *     - firmware/kapatagan_eye_cam/kapatagan_eye_cam.ino (ESP32-CAM)
 *
 * Safe AI-Thinker ESP32-CAM Wiring (leave microSD slot EMPTY!):
 *   - PROX_RAIN_L DO -> 1 kOhm -> GPIO13 (with 10 nF cap to GND, TCRT on 3.3V)
 *   - PROX_RAIN_R DO -> 1 kOhm -> GPIO14 (with 10 nF cap to GND, TCRT on 3.3V)
 *   - AJ-SR04M TRIG  -> GPIO15 direct (3.3V push-pull output)
 *   - AJ-SR04M ECHO  -> 10 kOhm / 18 kOhm divider (5V -> 3.21V) -> GPIO12
 *                       (18 kOhm to GND keeps GPIO12 safely LOW at boot!)
 *   - AJ-SR04M VCC   -> 5V (regulated 5V 2A rail), GND -> GND
 *   - NEVER attach sensors to GPIO0, GPIO2, GPIO4 (Flash LED), or GPIO16 (PSRAM)!
 */

#include <Arduino.h>
#include <WiFi.h>
#include <WebServer.h>
#include <Preferences.h>
#include "esp_camera.h"
#include "esp_heap_caps.h"

// ============================================================================
// 1. AI-Thinker OV2640 Pins + Safe Free GPIOs (microSD slot left empty)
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

constexpr uint8_t PIN_PROX_RAIN_L = 13;  // TCRT5000 Left DO via 1k + 10nF (SD unused)
constexpr uint8_t PIN_PROX_RAIN_R = 14;  // TCRT5000 Right DO via 1k + 10nF (SD unused)
constexpr uint8_t PIN_US_TRIG     = 15;  // AJ-SR04M TRIG direct (leaves boot pull-up OK)
constexpr uint8_t PIN_US_ECHO     = 12;  // AJ-SR04M ECHO via 10k/18k divider (LOW at boot)
constexpr uint8_t PIN_FLASH_LED   = 4;   // Keep forced LOW (never trigger blinding LED)

// ============================================================================
// 2. Rain Gauge, AJ-SR04M Ultrasonic & SoftAP Constants
// ============================================================================
constexpr float FUNNEL_CATCH_AREA_CM2     = 82.17f;
constexpr float MM_PER_TIP                = 0.20f;
constexpr bool  PROX_ACTIVE_LOW           = true;  // TCRT5000 DO goes LOW on reflection

constexpr unsigned long DEBOUNCE_MS               = 50UL;
constexpr unsigned long JAM_TIMEOUT_MS            = 10000UL;
constexpr unsigned long ALIGN_FAULT_MS            = 2000UL;
constexpr unsigned long SINGLE_SENSOR_MIN_MID_MS  = 250UL;
constexpr uint8_t       SINGLE_SENSOR_CYCLE_TRIG  = 3;
constexpr size_t        TIP_HISTORY_CAP           = 256;
constexpr unsigned long NVS_COMMIT_INTERVAL_MS    = 5000UL;

// AJ-SR04M Ultrasonic (Ilog River Column) Constants — Batangan Grid §6.3 & §7.2
constexpr float         DEFAULT_AIR_TEMP_C        = 28.0f;  // No BMP280 in Option B
constexpr float         US_MIN_VALID_CM           = 20.0f;  // AJ-SR04M top blind zone
constexpr float         US_MAX_VALID_CM           = 450.0f;
constexpr unsigned long US_PING_INTERVAL_MS       = 200UL;  // 1 ping / 200ms (non-blocking)
constexpr unsigned long US_ECHO_TIMEOUT_US        = 30000UL;
constexpr float         US_DEFAULT_ZERO_CM        = 45.0f;  // Clear 450 mm river tube default
constexpr float         ILOG_WATCH_LEVEL_CM       = 12.0f;
constexpr float         ILOG_RISE_ALERT_CM_MIN    = 3.0f;

constexpr char    AP_SSID[]          = "BatanganGrid-Demo";
constexpr char    AP_PASS[]          = "batangan2026";
constexpr uint8_t AP_CHANNEL         = 6;
constexpr size_t  MAX_JPEG_BYTES     = 98304;  // 96 KB heap/PSRAM buffer
constexpr unsigned long CAM_AUTO_COOLDOWN_MS = 60000UL;

// ============================================================================
// 3. Dual-Proximity Rain Gauge State Machine
// ============================================================================
enum BucketState : uint8_t {
  BUCKET_UNKNOWN = 0,
  BUCKET_LEFT,
  BUCKET_MID,
  BUCKET_RIGHT,
  BUCKET_BOTH_ERR
};

struct DebouncedChannel {
  uint8_t pin = 0;
  bool lastRaw = false;
  bool stable = false;
  unsigned long lastChangeMs = 0;

  void begin(uint8_t p, unsigned long now) {
    pin = p;
    pinMode(pin, INPUT);
    bool r = readRawActive();
    lastRaw = r;
    stable = r;
    lastChangeMs = now;
  }

  bool readRawActive() const {
    int level = digitalRead(pin);
    return PROX_ACTIVE_LOW ? (level == LOW) : (level == HIGH);
  }

  bool update(unsigned long now) {
    bool raw = readRawActive();
    if (raw != lastRaw) {
      lastRaw = raw;
      lastChangeMs = now;
    }
    if ((now - lastChangeMs) >= DEBOUNCE_MS && stable != raw) {
      stable = raw;
      return true;
    }
    return false;
  }
};

struct RainGauge {
  DebouncedChannel leftCh;
  DebouncedChannel rightCh;

  BucketState state = BUCKET_UNKNOWN;
  BucketState lastConfirmedSide = BUCKET_UNKNOWN;
  unsigned long stateEnteredMs = 0;
  unsigned long midEnteredMs = 0;
  bool wasInMid = false;

  uint32_t tipCount = 0;
  uint32_t pendingTipsForCam = 0;
  uint8_t sameSideReturnCycles = 0;

  bool jamFault = false;
  bool alignFault = false;
  bool singleSensorFallback = false;

  unsigned long tipTimesMs[TIP_HISTORY_CAP] = {0};
  size_t tipHead = 0;
  size_t tipStored = 0;

  bool nvsDirty = false;
  unsigned long lastNvsCommitMs = 0;

  void begin(uint32_t restoredTips, unsigned long now) {
    leftCh.begin(PIN_PROX_RAIN_L, now);
    rightCh.begin(PIN_PROX_RAIN_R, now);
    tipCount = restoredTips;
    state = evalState(leftCh.stable, rightCh.stable);
    stateEnteredMs = now;
    if (state == BUCKET_LEFT || state == BUCKET_RIGHT) {
      lastConfirmedSide = state;
    }
  }

  static BucketState evalState(bool lActive, bool rActive) {
    if (lActive && !rActive) return BUCKET_LEFT;
    if (!lActive && rActive) return BUCKET_RIGHT;
    if (!lActive && !rActive) return BUCKET_MID;
    return BUCKET_BOTH_ERR;
  }

  static const char* stateName(BucketState s) {
    switch (s) {
      case BUCKET_LEFT:     return "LEFT (-6 deg)";
      case BUCKET_MID:      return "MID (0 deg)";
      case BUCKET_RIGHT:    return "RIGHT (+6 deg)";
      case BUCKET_BOTH_ERR: return "BOTH_ERR (1,1)";
      default:              return "UNKNOWN";
    }
  }

  void recordTips(uint8_t deltaTips, unsigned long now) {
    for (uint8_t i = 0; i < deltaTips; ++i) {
      tipCount++;
      pendingTipsForCam++;
      tipTimesMs[tipHead] = now;
      tipHead = (tipHead + 1) % TIP_HISTORY_CAP;
      if (tipStored < TIP_HISTORY_CAP) tipStored++;
    }
    nvsDirty = true;
  }

  void resetAll(unsigned long now) {
    tipCount = 0;
    pendingTipsForCam = 0;
    tipHead = 0;
    tipStored = 0;
    sameSideReturnCycles = 0;
    jamFault = false;
    alignFault = false;
    singleSensorFallback = false;
    stateEnteredMs = now;
    nvsDirty = true;
  }

  uint8_t update(unsigned long now) {
    leftCh.update(now);
    rightCh.update(now);

    BucketState next = evalState(leftCh.stable, rightCh.stable);
    uint8_t newTips = 0;

    if (next != state) {
      state = next;
      stateEnteredMs = now;

      if (next == BUCKET_MID) {
        midEnteredMs = now;
        wasInMid = true;
      } else if (next == BUCKET_LEFT || next == BUCKET_RIGHT) {
        if (lastConfirmedSide == BUCKET_UNKNOWN) {
          lastConfirmedSide = next;
        } else if (next != lastConfirmedSide) {
          recordTips(1, now);
          newTips = 1;
          lastConfirmedSide = next;
          sameSideReturnCycles = 0;
          singleSensorFallback = false;
          Serial.printf("[RAIN] TIP #%lu -> %s | Total: %.2f mm\n",
                        static_cast<unsigned long>(tipCount),
                        stateName(next),
                        totalMm());
        } else if (wasInMid && (now - midEnteredMs) >= SINGLE_SENSOR_MIN_MID_MS) {
          if (sameSideReturnCycles < 255) sameSideReturnCycles++;
          if (sameSideReturnCycles >= SINGLE_SENSOR_CYCLE_TRIG) {
            singleSensorFallback = true;
            recordTips(2, now);
            newTips = 2;
            Serial.printf("[RAIN-FB] Single-sensor +2 tips -> Total #%lu (%.2f mm)\n",
                          static_cast<unsigned long>(tipCount), totalMm());
          }
        }
        wasInMid = false;
        jamFault = false;
        alignFault = false;
      }
    }

    jamFault   = (state == BUCKET_MID)      && ((now - stateEnteredMs) >= JAM_TIMEOUT_MS);
    alignFault = (state == BUCKET_BOTH_ERR) && ((now - stateEnteredMs) >= ALIGN_FAULT_MS);
    return newTips;
  }

  float totalMm() const { return static_cast<float>(tipCount) * MM_PER_TIP; }

  float rateMmPerHour(unsigned long windowMs, unsigned long now) const {
    if (tipStored == 0 || windowMs == 0) return 0.0f;
    uint32_t count = 0;
    for (size_t i = 0; i < tipStored; ++i) {
      if ((now - tipTimesMs[i]) <= windowMs) count++;
    }
    return static_cast<float>(count) * MM_PER_TIP * (3600000.0f / static_cast<float>(windowMs));
  }

  float effectiveRateMmPerHour(unsigned long now) const {
    float r5 = rateMmPerHour(300000UL, now);
    float r1 = rateMmPerHour(60000UL, now);
    return (r5 > r1) ? r5 : r1;
  }

  const char* pagasaBand(unsigned long now, bool& outOfRange) const {
    float rate = effectiveRateMmPerHour(now);
    outOfRange = (rate > 100.0f);
    if (outOfRange)    return "RED (OUT OF RANGE >100)";
    if (rate >= 30.0f) return "RED";
    if (rate >= 15.0f) return "ORANGE";
    if (rate >= 7.5f)  return "YELLOW";
    if (rate > 0.0f)   return "LIGHT";
    return "NORMAL";
  }
};

// ============================================================================
// 4. AJ-SR04M Ultrasonic River Gauge (Median of 5 Pings + 30 s Rise Rate)
// ============================================================================
struct UltrasonicGauge {
  float         pingBuf[5]       = {0};
  bool          pingValid[5]     = {false};
  uint8_t       pingIdx          = 0;
  unsigned long lastPingMs       = 0;

  float         zeroDistCm       = US_DEFAULT_ZERO_CM;
  float         medianDistCm     = 0.0f;
  float         riverLevelCm     = 0.0f;
  float         riseRateCmPerMin = 0.0f;
  bool          readingValid     = false;

  static constexpr size_t HIST_CAP = 35;
  float         histLevel[HIST_CAP] = {0};
  bool          histValid[HIST_CAP] = {false};
  size_t        histHead            = 0;
  size_t        histCount           = 0;
  unsigned long lastSample1HzMs     = 0;

  void begin(float savedZeroCm, unsigned long now) {
    pinMode(PIN_US_TRIG, OUTPUT);
    digitalWrite(PIN_US_TRIG, LOW);
    pinMode(PIN_US_ECHO, INPUT);
    zeroDistCm = (savedZeroCm >= US_MIN_VALID_CM && savedZeroCm <= US_MAX_VALID_CM)
                     ? savedZeroCm
                     : US_DEFAULT_ZERO_CM;
    lastPingMs = now;
    lastSample1HzMs = now;
  }

  void update(unsigned long now) {
    if ((now - lastPingMs) >= US_PING_INTERVAL_MS) {
      lastPingMs = now;

      digitalWrite(PIN_US_TRIG, LOW);
      delayMicroseconds(2);
      digitalWrite(PIN_US_TRIG, HIGH);
      delayMicroseconds(20);  // AJ-SR04M datasheet >= 10 us pulse
      digitalWrite(PIN_US_TRIG, LOW);

      unsigned long echoUs = pulseIn(PIN_US_ECHO, HIGH, US_ECHO_TIMEOUT_US);
      float speedCmPerUs = (331.3f + 0.606f * DEFAULT_AIR_TEMP_C) / 10000.0f;
      float dCm = static_cast<float>(echoUs) * speedCmPerUs * 0.5f;
      bool valid = (echoUs > 0UL) && (dCm >= US_MIN_VALID_CM) && (dCm <= US_MAX_VALID_CM);

      pingBuf[pingIdx] = dCm;
      pingValid[pingIdx] = valid;
      pingIdx = (pingIdx + 1) % 5;

      // Require >= 3 valid pings out of the last 5 for median filtering
      float vals[5];
      uint8_t n = 0;
      for (uint8_t i = 0; i < 5; ++i) {
        if (pingValid[i]) {
          vals[n++] = pingBuf[i];
        }
      }
      if (n >= 3) {
        for (uint8_t i = 1; i < n; ++i) {
          float k = vals[i];
          int j = static_cast<int>(i) - 1;
          while (j >= 0 && vals[j] > k) {
            vals[j + 1] = vals[j];
            j--;
          }
          vals[j + 1] = k;
        }
        medianDistCm = vals[n / 2];
        riverLevelCm = (zeroDistCm > medianDistCm) ? (zeroDistCm - medianDistCm) : 0.0f;
        readingValid = true;
      } else {
        readingValid = false;
        riseRateCmPerMin = 0.0f;
      }
    }

    if ((now - lastSample1HzMs) >= 1000UL) {
      lastSample1HzMs = now;
      histLevel[histHead] = riverLevelCm;
      histValid[histHead] = readingValid;
      histHead = (histHead + 1) % HIST_CAP;
      if (histCount < HIST_CAP) histCount++;

      if (readingValid && histCount >= 6) {
        size_t maxLook = min(static_cast<size_t>(30), histCount - 1);
        float foundRate = 0.0f;
        for (size_t back = maxLook; back >= 5; --back) {
          size_t idx = (histHead + HIST_CAP - 1 - back) % HIST_CAP;
          if (histValid[idx]) {
            foundRate = (riverLevelCm - histLevel[idx]) * (60.0f / static_cast<float>(back));
            break;
          }
        }
        riseRateCmPerMin = foundRate;
      } else {
        riseRateCmPerMin = 0.0f;
      }
    }
  }

  bool zeroNow() {
    if (!readingValid) return false;
    zeroDistCm = medianDistCm;
    riverLevelCm = 0.0f;
    riseRateCmPerMin = 0.0f;
    for (size_t i = 0; i < HIST_CAP; ++i) histValid[i] = false;
    histCount = 0;
    return true;
  }

  bool isAlert() const {
    return readingValid && (riverLevelCm >= ILOG_WATCH_LEVEL_CM || riseRateCmPerMin > ILOG_RISE_ALERT_CM_MIN);
  }

  const char* ilogState() const {
    if (!readingValid) return "NO READING";
    return isAlert() ? "ALERT" : "NORMAL";
  }
};

// ============================================================================
// 5. Globals & Camera Capture Helpers
// ============================================================================
WebServer server(80);
Preferences prefs;
RainGauge rain;
UltrasonicGauge us;

bool     camReady          = false;
uint8_t* camJpegBuf        = nullptr;
size_t   camJpegLen        = 0;
uint32_t camSnapshotCount  = 0;
unsigned long camLastSnapMs = 0;
unsigned long camLastAutoMs = 0;
unsigned long lastTeleMs    = 0;
String   camLastReason     = "Boot check";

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

bool initStandaloneCamera() {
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
    config.frame_size   = FRAMESIZE_SVGA;
    config.jpeg_quality = 14;
    config.fb_count     = 2;
  } else {
    config.frame_size   = FRAMESIZE_VGA;
    config.jpeg_quality = 16;
    config.fb_count     = 1;
  }

  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    Serial.printf("[CAM-ERR] init failed: 0x%x\n", err);
    return false;
  }

  for (int i = 0; i < 3; ++i) {
    camera_fb_t* w = esp_camera_fb_get();
    if (w) esp_camera_fb_return(w);
    delay(100);
  }
  return true;
}

bool captureSnapshotNow(const String& reason) {
  if (!camReady || !camJpegBuf) return false;
  // Grab & discard 1 stale frame if double-buffered so frame is fresh
  camera_fb_t* stale = esp_camera_fb_get();
  if (stale) esp_camera_fb_return(stale);

  camera_fb_t* fb = esp_camera_fb_get();
  if (!fb) return false;

  bool copied = false;
  if (fb->len <= MAX_JPEG_BYTES) {
    memcpy(camJpegBuf, fb->buf, fb->len);
    camJpegLen = fb->len;
    camSnapshotCount++;
    camLastSnapMs = millis();
    camLastReason = reason;
    copied = true;
    Serial.printf("[CAM] Captured %u B (%s)\n", static_cast<unsigned>(camJpegLen), reason.c_str());
  } else {
    Serial.printf("[CAM-ERR] Frame %u B > buffer %u B\n",
                  static_cast<unsigned>(fb->len), static_cast<unsigned>(MAX_JPEG_BYTES));
  }
  esp_camera_fb_return(fb);
  return copied;
}

// ============================================================================
// 5. Web Endpoints
// ============================================================================
void handleLatestJpg() {
  if (!camJpegBuf || camJpegLen == 0) {
    server.send(404, "text/plain", "No frame captured yet");
    return;
  }
  WiFiClient client = server.client();
  client.printf(
      "HTTP/1.1 200 OK\r\n"
      "Content-Type: image/jpeg\r\n"
      "Content-Length: %u\r\n"
      "Cache-Control: no-store, max-age=0\r\n"
      "Connection: close\r\n\r\n",
      static_cast<unsigned>(camJpegLen));
  size_t sent = 0;
  while (sent < camJpegLen && client.connected()) {
    size_t chunk = min(static_cast<size_t>(2048), camJpegLen - sent);
    size_t w = client.write(camJpegBuf + sent, chunk);
    if (w == 0) break;
    sent += w;
  }
  client.stop();
}

void handleCapturePost() {
  bool ok = captureSnapshotNow("Dashboard Capture Button");
  server.send(ok ? 200 : 500, "application/json", ok ? "{\"ok\":true}" : "{\"ok\":false}");
}

void handleRainReset() {
  rain.resetAll(millis());
  prefs.putULong("tips", 0);
  rain.nvsDirty = false;
  server.send(200, "application/json", "{\"reset\":true}");
}

void handleRiverZero() {
  if (!us.zeroNow()) {
    server.send(409, "application/json", "{\"zeroed\":false,\"err\":\"No valid AJ-SR04M reading\"}");
    return;
  }
  prefs.putFloat("us_zero", us.zeroDistCm);
  Serial.printf("[ILOG] River zero calibrated at %.1f cm\n", us.zeroDistCm);
  server.send(200, "application/json", "{\"zeroed\":true}");
}

void handleStatusJson() {
  unsigned long now = millis();
  bool oor = false;
  const char* band = rain.pagasaBand(now, oor);
  bool floodWatch = (rain.effectiveRateMmPerHour(now) >= 7.5f) &&
                    us.readingValid &&
                    (us.riseRateCmPerMin > ILOG_RISE_ALERT_CM_MIN);

  String json = "{";
  json += "\"tips\":" + String(rain.tipCount) + ",";
  json += "\"rain_mm\":" + String(rain.totalMm(), 2) + ",";
  json += "\"rate_5m_mmh\":" + String(rain.rateMmPerHour(300000UL, now), 2) + ",";
  json += "\"rate_1m_mmh\":" + String(rain.rateMmPerHour(60000UL, now), 2) + ",";
  json += "\"band\":\"" + String(band) + "\",";
  json += "\"bucket_state\":\"" + String(RainGauge::stateName(rain.state)) + "\",";
  json += "\"prox_l\":" + String(rain.leftCh.stable ? 1 : 0) + ",";
  json += "\"prox_r\":" + String(rain.rightCh.stable ? 1 : 0) + ",";
  json += "\"jam_fault\":" + String(rain.jamFault ? "true" : "false") + ",";
  json += "\"single_fallback\":" + String(rain.singleSensorFallback ? "true" : "false") + ",";
  json += "\"us_valid\":" + String(us.readingValid ? "true" : "false") + ",";
  json += "\"us_dist_cm\":" + String(us.medianDistCm, 1) + ",";
  json += "\"river_level_cm\":" + String(us.riverLevelCm, 1) + ",";
  json += "\"river_rise_cm_min\":" + String(us.riseRateCmPerMin, 1) + ",";
  json += "\"river_zero_cm\":" + String(us.zeroDistCm, 1) + ",";
  json += "\"ilog_state\":\"" + String(us.ilogState()) + "\",";
  json += "\"flood_watch\":" + String(floodWatch ? "true" : "false") + ",";
  json += "\"cam_snapshots\":" + String(camSnapshotCount) + ",";
  json += "\"cam_bytes\":" + String(static_cast<unsigned>(camJpegLen)) + ",";
  json += "\"cam_reason\":\"" + camLastReason + "\"";
  json += "}";
  server.send(200, "application/json", json);
}

void handleRootHtml() {
  static const char HTML[] PROGMEM = R"HTML(<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ESP32-CAM Option B: Rain + AJ-SR04M Bench Node</title>
<style>
  body{font-family:system-ui,sans-serif;background:#0f172a;color:#e2e8f0;margin:0;padding:16px}
  .wrap{max-width:780px;margin:0 auto}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(165px,1fr));gap:10px;margin:12px 0}
  .card{background:#1e293b;border:1px solid #334155;border-radius:10px;padding:12px}.val{font-size:1.35rem;font-weight:700;color:#38bdf8}
  .lbl{font-size:.75rem;color:#94a3b8;text-transform:uppercase}.note{background:#78350f;color:#fef3c7;padding:8px 12px;border-radius:8px;font-size:.82rem;margin-bottom:10px}
  .fw{background:#1e3a8a;border:1px solid #60a5fa;color:#dbeafe;padding:9px 12px;border-radius:8px;font-weight:700;display:none;margin-bottom:10px}
  button{border:0;border-radius:8px;padding:10px 14px;font-weight:700;cursor:pointer;margin-right:8px;margin-bottom:8px}
  .b1{background:#2563eb;color:#fff}.b2{background:#0f766e;color:#fff}.b3{background:#475569;color:#fff}
  img{width:100%;border-radius:10px;border:1px solid #334155;margin-top:8px;background:#020617}
</style></head>
<body><div class="wrap">
  <h2>Standalone ESP32-CAM: Rain + AJ-SR04M Ultrasonic</h2>
  <div class="note">Option B Bench Mode: TCRT5000 (IO13/14) + AJ-SR04M (TRIG=IO15, ECHO=IO12 10k/18k) + OV2640 (No BMP280/VBAT/SD).</div>
  <div id="fw" class="fw">FLOOD WATCH (R2): Rain &gt;= Yellow AND River Rising Rapidly!</div>
  <div class="grid">
    <div class="card"><div class="lbl">Rainfall</div><div id="mm" class="val">0.00 mm</div><div id="tips">0 tips · NORMAL</div></div>
    <div class="card"><div class="lbl">Rate (5m / 1m)</div><div id="rt" class="val">0.0 mm/h</div><div id="ir">L=0 | R=0</div></div>
    <div class="card"><div class="lbl">River Level (AJ-SR04M)</div><div id="lv" class="val">-- cm</div><div id="rs">Rise: -- cm/min</div></div>
    <div class="card"><div class="lbl">Ultrasonic / Cam</div><div id="dst" class="val">Dist: --</div><div id="sn">Snapshots: 0</div></div>
  </div>
  <button class="b1" onclick="cap()">Capture Snapshot</button>
  <button class="b2" onclick="zr()">Zero River</button>
  <button class="b3" onclick="rst()">Reset Rain Total</button>
  <img id="pic" src="/latest.jpg" alt="Camera view">
</div>
<script>
let ls = -1;
async function poll(){
  try{
    const r = await fetch('/api/status'); const d = await r.json();
    document.getElementById('mm').textContent = d.rain_mm.toFixed(2)+' mm';
    document.getElementById('tips').textContent = d.tips+' tips · '+d.band;
    document.getElementById('rt').textContent = d.rate_5m_mmh.toFixed(1)+' / '+d.rate_1m_mmh.toFixed(1)+' mm/h';
    document.getElementById('ir').textContent = 'L='+d.prox_l+' | R='+d.prox_r+' ('+d.bucket_state+')';
    document.getElementById('lv').textContent = d.us_valid ? (d.river_level_cm.toFixed(1)+' cm') : 'NO READING';
    document.getElementById('rs').textContent = d.us_valid ? ('Rise: '+d.river_rise_cm_min.toFixed(1)+' cm/min ['+d.ilog_state+']') : 'Check >=20 cm blind zone';
    document.getElementById('dst').textContent = d.us_valid ? ('Dist: '+d.us_dist_cm.toFixed(1)+' cm') : 'Dist: Timeout';
    document.getElementById('sn').textContent = 'Snapshots: '+d.cam_snapshots+' ('+d.cam_reason+')';
    document.getElementById('fw').style.display = d.flood_watch ? 'block' : 'none';
    if(d.cam_snapshots !== ls && d.cam_bytes > 0){ ls = d.cam_snapshots; document.getElementById('pic').src='/latest.jpg?t='+Date.now(); }
  }catch(e){}
}
async function cap(){ await fetch('/capture',{method:'POST'}); poll(); }
async function zr(){ const r=await fetch('/api/river/zero',{method:'POST'}); if(!r.ok)alert('Wait for valid >=20 cm ultrasonic reading'); poll(); }
async function rst(){ await fetch('/api/rain/reset',{method:'POST'}); poll(); }
setInterval(poll, 1200); poll();
</script></body></html>)HTML";
  server.send_P(200, "text/html", HTML);
}

// ============================================================================
// 6. Setup & Loop
// ============================================================================
void setup() {
  // Always keep GPIO4 Flash LED OFF
  pinMode(PIN_FLASH_LED, OUTPUT);
  digitalWrite(PIN_FLASH_LED, LOW);

  Serial.begin(115200);
  delay(200);
  Serial.println("\n=== Batangan Grid v3.0 — Standalone ESP32-CAM Rain + AJ-SR04M Demo ===");

  camJpegBuf = static_cast<uint8_t*>(
      psramFound() ? heap_caps_malloc(MAX_JPEG_BYTES, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT)
                   : malloc(MAX_JPEG_BYTES));

  prefs.begin("kapatagan_cam", false);
  uint32_t savedTips = prefs.getULong("tips", 0);
  float savedZero = prefs.getFloat("us_zero", US_DEFAULT_ZERO_CM);
  unsigned long now = millis();
  rain.begin(savedTips, now);
  rain.lastNvsCommitMs = now;
  us.begin(savedZero, now);

  camReady = initStandaloneCamera();
  if (camReady) {
    captureSnapshotNow("Startup preview");
  }

  WiFi.mode(WIFI_AP);
  WiFi.softAPConfig(IPAddress(192, 168, 4, 1), IPAddress(192, 168, 4, 1), IPAddress(255, 255, 255, 0));
  WiFi.softAP(AP_SSID, AP_PASS, AP_CHANNEL);
  Serial.printf("[WIFI] SoftAP '%s' -> http://%s/\n", AP_SSID, WiFi.softAPIP().toString().c_str());

  server.on("/", HTTP_GET, handleRootHtml);
  server.on("/api/status", HTTP_GET, handleStatusJson);
  server.on("/latest.jpg", HTTP_GET, handleLatestJpg);
  server.on("/capture", HTTP_POST, handleCapturePost);
  server.on("/api/river/zero", HTTP_POST, handleRiverZero);
  server.on("/api/rain/reset", HTTP_POST, handleRainReset);
  server.begin();
}

void loop() {
  unsigned long now = millis();
  server.handleClient();
  rain.update(now);
  us.update(now);

  if (rain.nvsDirty && (now - rain.lastNvsCommitMs) >= NVS_COMMIT_INTERVAL_MS) {
    prefs.putULong("tips", rain.tipCount);
    rain.nvsDirty = false;
    rain.lastNvsCommitMs = now;
  }

  bool rainTrig = (rain.effectiveRateMmPerHour(now) >= 7.5f) && (rain.pendingTipsForCam > 0);
  bool floodWatch = (rain.effectiveRateMmPerHour(now) >= 7.5f) &&
                    us.readingValid &&
                    (us.riseRateCmPerMin > ILOG_RISE_ALERT_CM_MIN);
  bool ilogAlert = us.isAlert();

  if (rainTrig || floodWatch || ilogAlert) {
    if (rainTrig) rain.pendingTipsForCam = 0;
    if (camLastAutoMs == 0 || (now - camLastAutoMs) >= CAM_AUTO_COOLDOWN_MS) {
      camLastAutoMs = now;
      const char* why = floodWatch ? "Flood Watch (Rain + AJ-SR04M Rise)"
                        : (ilogAlert ? "Ilog Ultrasonic Alert" : "Rain Advisory >= YELLOW");
      captureSnapshotNow(why);
    }
  }

  if ((now - lastTeleMs) >= 2000UL) {
    lastTeleMs = now;
    if (us.readingValid) {
      Serial.printf("[STAT] Tips=%lu (%.2f mm) | L=%d R=%d | River=%.1f cm (Dist=%.1f, Rise=%.1f/m [%s])\n",
                    static_cast<unsigned long>(rain.tipCount),
                    rain.totalMm(),
                    rain.leftCh.stable ? 1 : 0,
                    rain.rightCh.stable ? 1 : 0,
                    us.riverLevelCm,
                    us.medianDistCm,
                    us.riseRateCmPerMin,
                    us.ilogState());
    } else {
      Serial.printf("[STAT] Tips=%lu (%.2f mm) | L=%d R=%d | River=NO READING (check >=20 cm blind zone)\n",
                    static_cast<unsigned long>(rain.tipCount),
                    rain.totalMm(),
                    rain.leftCh.stable ? 1 : 0,
                    rain.rightCh.stable ? 1 : 0);
    }
  }
}

/*
 * Batangan Grid v3.0 — Node B (Kapatagan) Main Controller
 * Target Board: 38-Pin ESP32-WROOM-32 (ESP32-DevKitC V4, 19x2 Socket on 7x9 cm Perfboard)
 *
 * Implements:
 *   1. Dry Dual-Proximity Tipping Bucket Rain Gauge (2x TCRT5000/HW-201 on GPIO32 & GPIO33)
 *      - Measured 82.17 cm^2 funnel catch area -> 0.20 mm/tip (1.64 mL/tip; 1 mm = 8.22 mL)
 *      - Independent 50 ms debounce, strict (1,0) <-> (0,1) transition counting
 *      - Jam detection (MID >= 10 s), alignment warning ((1,1) >= 2 s), single-sensor fallback
 *      - PAGASA rainfall rate bands + throttling-safe NVS persistence
 *   2. High-Side Switched Eye Camera Controller (GPIO25 -> 2N2222A + IRF9540N + 470 uF bulk cap)
 *      - Keeps AI-Thinker ESP32-CAM at 0 mA idle
 *      - Auto-triggers on Yellow/Orange/Red rainfall rate (<= 1/min) or manual SW1 / dashboard trigger
 *      - Cuts SW_5V immediately after multipart JPEG upload (with 1 retry on timeout)
 *   3. Local Wi-Fi SoftAP ("BatanganGrid-Demo", 192.168.4.1, Channel 6)
 *      - Binary-safe multipart upload endpoint POST /api/cam/upload (64 KB heap buffer)
 *      - Mobile dashboard at /, JSON at /api/status, JPEG at /latest.jpg
 *
 * Wiring Reference: See ../../firmware/README.md and ../../PERFBOARD_WIRING_GUIDE.md
 */

#include <Arduino.h>
#include <WiFi.h>
#include <WebServer.h>
#include <Preferences.h>
#include <esp_heap_caps.h>

// ============================================================================
// 1. Hardware Pin Definitions (38-Pin ESP32-WROOM-32 on 7x9 cm Perfboard)
//    NEVER use Flash SPI GPIO6..11 (Pins 16..18, 20..22) or strap GPIO12 (Pin 13).
// ============================================================================
constexpr uint8_t PIN_PROX_RAIN_L = 32;  // Physical Pin 7  (IO32) <- 1k + 10nF RC filter
constexpr uint8_t PIN_PROX_RAIN_R = 33;  // Physical Pin 8  (IO33) <- 1k + 10nF RC filter
constexpr uint8_t PIN_CAM_SW_5V   = 25;  // Physical Pin 9  (IO25) -> 1k base to 2N2222A + IRF9540N
constexpr uint8_t PIN_STATUS_LED  = 2;   // Physical Pin 24 (IO2)  -> 1k -> Green LED -> GND
constexpr uint8_t PIN_USER_BTN    = 0;   // Physical Pin 25 (IO0)  -> SW1 tactile button -> GND

// Documented expansion pins already wired on the 7x9 cm Kapatagan perfboard map
// (Uncomment and integrate Wire/Ultrasonic/ADC1 drivers when stacking BMP280 & JSN-SR04T):
// constexpr uint8_t PIN_VBAT_ADC  = 36; // Physical Pin 3  (VP/IO36) 100k/100k + 100nF
// constexpr uint8_t PIN_US_TRIG   = 17; // Physical Pin 28 (IO17)
// constexpr uint8_t PIN_US_ECHO   = 18; // Physical Pin 30 (IO18) <- 10k/18k divider (skip Pin 29!)
// constexpr uint8_t PIN_I2C_SDA   = 21; // Physical Pin 33 (IO21) BMP280 SDA
// constexpr uint8_t PIN_I2C_SCL   = 22; // Physical Pin 36 (IO22) BMP280 SCL

// ============================================================================
// 2. Rain Gauge Calibration & Proximity Logic Constants
// ============================================================================
constexpr float FUNNEL_CATCH_AREA_CM2     = 82.17f;  // Measured tipping bucket_funnel.stl
constexpr float MM_PER_TIP                = 0.20f;   // ~1.64 mL per tip (1 mm = 8.22 mL)

// Standard TCRT5000 / HW-201 / FC-51 LM393 DO pulls LOW when white bucket flag is close.
// Flip to false if your comparator module outputs HIGH on reflection.
constexpr bool PROX_ACTIVE_LOW            = true;

constexpr unsigned long DEBOUNCE_MS               = 50UL;
constexpr unsigned long JAM_TIMEOUT_MS            = 10000UL;
constexpr unsigned long ALIGN_FAULT_MS            = 2000UL;
constexpr unsigned long SINGLE_SENSOR_MIN_MID_MS  = 250UL;
constexpr uint8_t       SINGLE_SENSOR_CYCLE_TRIG  = 3;
constexpr size_t        TIP_HISTORY_CAP           = 256;

constexpr unsigned long NVS_COMMIT_INTERVAL_MS    = 5000UL;
constexpr unsigned long BTN_LONG_PRESS_MS         = 3000UL;

// ============================================================================
// 3. SoftAP Wi-Fi & Camera Control Constants
// ============================================================================
constexpr char          AP_SSID[]             = "BatanganGrid-Demo";
constexpr char          AP_PASS[]             = "batangan2026";
constexpr uint8_t       AP_CHANNEL            = 6;
constexpr size_t        MAX_JPEG_BYTES        = 65536;  // 64 KB heap buffer for SVGA/VGA JPEG

constexpr unsigned long CAM_UPLOAD_TIMEOUT_MS = 15000UL;
constexpr unsigned long CAM_RETRY_OFF_MS      = 1000UL;
constexpr unsigned long CAM_AUTO_COOLDOWN_MS  = 60000UL; // Max 1 auto-snapshot per minute
constexpr uint8_t       CAM_MAX_ATTEMPTS      = 2;       // Initial try + 1 retry

// ============================================================================
// 4. Dual-Proximity Rain Gauge State Machine
// ============================================================================
enum BucketState : uint8_t {
  BUCKET_UNKNOWN = 0,
  BUCKET_LEFT,      // (L=1, R=0) Resting at -6 deg
  BUCKET_MID,       // (L=0, R=0) Mid-swing (~0 deg)
  BUCKET_RIGHT,     // (L=0, R=1) Resting at +6 deg
  BUCKET_BOTH_ERR   // (L=1, R=1) Misalignment / stray sunlight
};

struct DebouncedChannel {
  uint8_t pin;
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
      if (tipStored < TIP_HISTORY_CAP) {
        tipStored++;
      }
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

  // Returns number of newly registered tips (0, 1, or 2 in fallback cycle recovery)
  uint8_t update(unsigned long now) {
    leftCh.update(now);
    rightCh.update(now);

    BucketState next = evalState(leftCh.stable, rightCh.stable);
    uint8_t newTips = 0;

    if (next != state) {
      BucketState prev = state;
      state = next;
      stateEnteredMs = now;

      if (next == BUCKET_MID) {
        midEnteredMs = now;
        wasInMid = true;
      } else if (next == BUCKET_LEFT || next == BUCKET_RIGHT) {
        if (lastConfirmedSide == BUCKET_UNKNOWN) {
          // First settled reading at startup: anchor reference side without phantom tip
          lastConfirmedSide = next;
          Serial.printf("[RAIN] Initial bucket side anchored: %s\n", stateName(next));
        } else if (next != lastConfirmedSide) {
          // Verified full transition (1,0) -> (0,1) or (0,1) -> (1,0)
          recordTips(1, now);
          newTips = 1;
          lastConfirmedSide = next;
          sameSideReturnCycles = 0;
          if (singleSensorFallback) {
            singleSensorFallback = false;
            Serial.println("[RAIN] Partner sensor recovered; dual-sensor mode restored.");
          }
          Serial.printf("[RAIN] TIP #%lu -> %s | Total: %.2f mm\n",
                        static_cast<unsigned long>(tipCount),
                        stateName(next),
                        totalMm());
        } else {
          // Returned to SAME side without detecting opposite side
          if (wasInMid && (now - midEnteredMs) >= SINGLE_SENSOR_MIN_MID_MS) {
            if (sameSideReturnCycles < 255) sameSideReturnCycles++;
            if (sameSideReturnCycles >= SINGLE_SENSOR_CYCLE_TRIG) {
              if (!singleSensorFallback) {
                singleSensorFallback = true;
                Serial.println("[WARN] Opposite IR sensor silent; entering single-sensor fallback.");
              }
              recordTips(2, now);
              newTips = 2;
              Serial.printf("[RAIN-FB] Fallback +2 tips -> Total #%lu (%.2f mm)\n",
                            static_cast<unsigned long>(tipCount), totalMm());
            }
          }
        }
        wasInMid = false;
        jamFault = false;
        alignFault = false;
      } else if (next == BUCKET_BOTH_ERR) {
        Serial.printf("[WARN] Both IR sensors active (prev=%s) — check flag/daylight.\n", stateName(prev));
      }
    }

    jamFault   = (state == BUCKET_MID)      && ((now - stateEnteredMs) >= JAM_TIMEOUT_MS);
    alignFault = (state == BUCKET_BOTH_ERR) && ((now - stateEnteredMs) >= ALIGN_FAULT_MS);
    return newTips;
  }

  float totalMm() const {
    return static_cast<float>(tipCount) * MM_PER_TIP;
  }

  float rateMmPerHour(unsigned long windowMs, unsigned long now) const {
    if (tipStored == 0 || windowMs == 0) return 0.0f;
    uint32_t count = 0;
    for (size_t i = 0; i < tipStored; ++i) {
      unsigned long t = tipTimesMs[i];
      if ((now - t) <= windowMs) {
        count++;
      }
    }
    return static_cast<float>(count) * MM_PER_TIP * (3600000.0f / static_cast<float>(windowMs));
  }

  float effectiveRateMmPerHour(unsigned long now) const {
    float r5 = rateMmPerHour(300000UL, now); // Standard 5-min storm rate
    float r1 = rateMmPerHour(60000UL, now);  // Fast 1-min bench stimulus detection
    return (r5 > r1) ? r5 : r1;
  }

  const char* pagasaBand(unsigned long now, bool& outOfRange) const {
    float rate = effectiveRateMmPerHour(now);
    outOfRange = (rate > 100.0f);
    if (outOfRange)       return "RED (OUT OF RANGE >100)";
    if (rate >= 30.0f)    return "RED";
    if (rate >= 15.0f)    return "ORANGE";
    if (rate >= 7.5f)     return "YELLOW";
    if (rate > 0.0f)      return "LIGHT";
    return "NORMAL";
  }
};

// ============================================================================
// 5. Switched Eye Camera & Binary JPEG Buffer State
// ============================================================================
enum CamCtrlState : uint8_t {
  CAM_IDLE = 0,
  CAM_POWERING_ON,
  CAM_RETRY_WAIT,
  CAM_COOLDOWN
};

WebServer server(80);
Preferences prefs;
RainGauge rain;

uint8_t* camJpegBuf         = nullptr;
size_t   camJpegLen         = 0;
bool     camUploadBusy      = false;
bool     camUploadOverflow  = false;
size_t   camUploadWriteIdx  = 0;
volatile bool camUploadDone = false;

CamCtrlState  camState          = CAM_IDLE;
unsigned long camStateMs        = 0;
unsigned long camLastAutoTrigMs = 0;
unsigned long camLastSnapshotMs = 0;
uint32_t      camSnapshotCount  = 0;
uint8_t       camAttempt        = 0;
String        camTriggerReason  = "Boot idle (0 mA off)";
String        camLastError      = "None";

// Button & telemetry timing
bool          btnStableHigh     = true;
bool          btnLastRawHigh    = true;
unsigned long btnChangeMs       = 0;
unsigned long btnPressStartMs   = 0;
bool          btnLongHandled    = false;
unsigned long lastTelemetryMs   = 0;
unsigned long lastLedMs         = 0;
bool          ledState          = false;

// ============================================================================
// 6. Helper Functions
// ============================================================================
const char* camStateStr(CamCtrlState s) {
  switch (s) {
    case CAM_IDLE:        return "IDLE (0 mA OFF)";
    case CAM_POWERING_ON: return "POWERED (WAITING UPLOAD)";
    case CAM_RETRY_WAIT:  return "RETRY POWER CYCLE";
    case CAM_COOLDOWN:    return "COOLDOWN (OFF)";
    default:              return "UNKNOWN";
  }
}

void triggerCameraCapture(const String& reason, bool isManual, unsigned long now) {
  if (camState == CAM_POWERING_ON || camState == CAM_RETRY_WAIT) {
    return; // Capture cycle already active
  }
  if (!isManual && camLastAutoTrigMs != 0 && (now - camLastAutoTrigMs) < CAM_AUTO_COOLDOWN_MS) {
    return; // Enforce <= 1 auto snapshot per minute
  }
  if (!isManual) {
    camLastAutoTrigMs = now;
  }
  camAttempt = 1;
  camUploadDone = false;
  camTriggerReason = reason;
  camLastError = "None";
  camState = CAM_POWERING_ON;
  camStateMs = now;
  digitalWrite(PIN_CAM_SW_5V, HIGH);
  Serial.printf("[CAM] Switched +5V ON (GPIO25=HIGH) -> Attempt 1/%u | Reason: %s\n",
                CAM_MAX_ATTEMPTS, reason.c_str());
}

void updateCameraController(unsigned long now) {
  if (camState == CAM_POWERING_ON) {
    if (camUploadDone) {
      digitalWrite(PIN_CAM_SW_5V, LOW);
      camUploadDone = false;
      camState = CAM_COOLDOWN;
      camStateMs = now;
      Serial.printf("[CAM] Upload complete (%u bytes). Switched +5V OFF (0 mA).\n",
                    static_cast<unsigned>(camJpegLen));
      return;
    }
    if ((now - camStateMs) >= CAM_UPLOAD_TIMEOUT_MS) {
      digitalWrite(PIN_CAM_SW_5V, LOW);
      if (camAttempt < CAM_MAX_ATTEMPTS) {
        camState = CAM_RETRY_WAIT;
        camStateMs = now;
        camLastError = "Upload timeout on try 1, retrying...";
        Serial.println("[CAM] Timeout waiting for ESP32-CAM; cycling power for retry...");
      } else {
        camState = CAM_COOLDOWN;
        camStateMs = now;
        camLastError = "Timeout after retry (check J7 power/470uF cap)";
        Serial.println("[CAM] Timeout after retry! Switched +5V forced OFF.");
      }
    }
  } else if (camState == CAM_RETRY_WAIT) {
    if ((now - camStateMs) >= CAM_RETRY_OFF_MS) {
      camAttempt++;
      camUploadDone = false;
      camState = CAM_POWERING_ON;
      camStateMs = now;
      digitalWrite(PIN_CAM_SW_5V, HIGH);
      Serial.printf("[CAM] Retry power ON -> Attempt %u/%u\n", camAttempt, CAM_MAX_ATTEMPTS);
    }
  } else if (camState == CAM_COOLDOWN) {
    if ((now - camStateMs) >= 2000UL) {
      camState = CAM_IDLE;
      camStateMs = now;
    }
  }
}

void flushNvsIfNeeded(unsigned long now, bool force = false) {
  if (!rain.nvsDirty) return;
  if (force || (now - rain.lastNvsCommitMs) >= NVS_COMMIT_INTERVAL_MS) {
    prefs.putULong("tips", rain.tipCount);
    rain.nvsDirty = false;
    rain.lastNvsCommitMs = now;
  }
}

void handleUserButton(unsigned long now) {
  bool rawHigh = (digitalRead(PIN_USER_BTN) == HIGH);
  if (rawHigh != btnLastRawHigh) {
    btnLastRawHigh = rawHigh;
    btnChangeMs = now;
  }
  if ((now - btnChangeMs) >= DEBOUNCE_MS && btnStableHigh != rawHigh) {
    btnStableHigh = rawHigh;
    if (!btnStableHigh) {
      btnPressStartMs = now;
      btnLongHandled = false;
    } else {
      if (!btnLongHandled) {
        triggerCameraCapture("SW1 Manual Pushbutton", true, now);
      }
    }
  }
  if (!btnStableHigh && !btnLongHandled && (now - btnPressStartMs) >= BTN_LONG_PRESS_MS) {
    btnLongHandled = true;
    rain.resetAll(now);
    flushNvsIfNeeded(now, true);
    Serial.println("[BTN] 3s hold -> Rain total & faults RESET to 0.00 mm.");
  }
}

void updateStatusLed(unsigned long now) {
  unsigned long period = (camState == CAM_POWERING_ON) ? 180UL : (rain.jamFault ? 300UL : 1000UL);
  if ((now - lastLedMs) >= period) {
    lastLedMs = now;
    ledState = !ledState;
    digitalWrite(PIN_STATUS_LED, ledState ? HIGH : LOW);
  }
}

// ============================================================================
// 7. Web Server Handlers (Binary-Safe Multipart Upload & Serving)
// ============================================================================
void handleCamUploadChunk() {
  HTTPUpload& up = server.upload();
  if (up.status == UPLOAD_FILE_START) {
    camUploadBusy = true;
    camUploadOverflow = false;
    camUploadDone = false;
    camUploadWriteIdx = 0;
  } else if (up.status == UPLOAD_FILE_WRITE) {
    if (!camJpegBuf) {
      camUploadOverflow = true;
      return;
    }
    if ((camUploadWriteIdx + up.currentSize) <= MAX_JPEG_BYTES) {
      memcpy(camJpegBuf + camUploadWriteIdx, up.buf, up.currentSize);
      camUploadWriteIdx += up.currentSize;
    } else {
      camUploadOverflow = true;
    }
  } else if (up.status == UPLOAD_FILE_END) {
    bool validJpeg = (!camUploadOverflow) &&
                     (camUploadWriteIdx > 2) &&
                     (camJpegBuf[0] == 0xFF) &&
                     (camJpegBuf[1] == 0xD8);
    if (validJpeg) {
      camJpegLen = camUploadWriteIdx;
      camLastSnapshotMs = millis();
      camSnapshotCount++;
      camUploadDone = true;
      camLastError = "None";
    } else {
      camLastError = camUploadOverflow ? "JPEG exceeded 64 KB buffer" : "Invalid JPEG header";
      Serial.printf("[CAM-ERR] Upload rejected: %s (%u B)\n",
                    camLastError.c_str(), static_cast<unsigned>(camUploadWriteIdx));
    }
    camUploadBusy = false;
  } else if (up.status == UPLOAD_FILE_ABORTED) {
    camUploadOverflow = true;
    camUploadBusy = false;
    camLastError = "Multipart upload aborted";
  }
}

void handleCamUploadDone() {
  if (camUploadOverflow || !camUploadDone) {
    server.send(413, "text/plain", camLastError);
    return;
  }
  server.send(200, "application/json", "{\"ok\":true}");
}

void handleLatestJpg() {
  if (camUploadBusy) {
    server.send(503, "text/plain", "Camera upload in progress");
    return;
  }
  if (!camJpegBuf || camJpegLen == 0) {
    server.send(404, "text/plain", "No snapshot captured yet");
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
    size_t wrote = client.write(camJpegBuf + sent, chunk);
    if (wrote == 0) break;
    sent += wrote;
  }
  client.stop();
}

void handleStatusJson() {
  unsigned long now = millis();
  bool outOfRange = false;
  const char* band = rain.pagasaBand(now, outOfRange);
  float rate1 = rain.rateMmPerHour(60000UL, now);
  float rate5 = rain.rateMmPerHour(300000UL, now);

  String json;
  json.reserve(512);
  json += "{";
  json += "\"uptime_s\":" + String(now / 1000UL) + ",";
  json += "\"tips\":" + String(rain.tipCount) + ",";
  json += "\"rain_mm\":" + String(rain.totalMm(), 2) + ",";
  json += "\"rate_1m_mmh\":" + String(rate1, 2) + ",";
  json += "\"rate_5m_mmh\":" + String(rate5, 2) + ",";
  json += "\"band\":\"" + String(band) + "\",";
  json += "\"out_of_range\":" + String(outOfRange ? "true" : "false") + ",";
  json += "\"bucket_state\":\"" + String(RainGauge::stateName(rain.state)) + "\",";
  json += "\"prox_l\":" + String(rain.leftCh.stable ? 1 : 0) + ",";
  json += "\"prox_r\":" + String(rain.rightCh.stable ? 1 : 0) + ",";
  json += "\"jam_fault\":" + String(rain.jamFault ? "true" : "false") + ",";
  json += "\"align_fault\":" + String(rain.alignFault ? "true" : "false") + ",";
  json += "\"single_fallback\":" + String(rain.singleSensorFallback ? "true" : "false") + ",";
  json += "\"cam_state\":\"" + String(camStateStr(camState)) + "\",";
  json += "\"cam_power_on\":" + String(digitalRead(PIN_CAM_SW_5V) == HIGH ? "true" : "false") + ",";
  json += "\"cam_snapshots\":" + String(camSnapshotCount) + ",";
  json += "\"cam_bytes\":" + String(static_cast<unsigned>(camJpegLen)) + ",";
  json += "\"cam_last_age_s\":" + String(camLastSnapshotMs ? (now - camLastSnapshotMs) / 1000UL : 0) + ",";
  json += "\"cam_reason\":\"" + camTriggerReason + "\",";
  json += "\"cam_err\":\"" + camLastError + "\"";
  json += "}";
  server.send(200, "application/json", json);
}

void handleManualTrigger() {
  triggerCameraCapture("Web Dashboard Manual Trigger", true, millis());
  server.send(200, "application/json", "{\"triggered\":true}");
}

void handleRainReset() {
  unsigned long now = millis();
  rain.resetAll(now);
  flushNvsIfNeeded(now, true);
  Serial.println("[HTTP] Rain counter reset via dashboard.");
  server.send(200, "application/json", "{\"reset\":true}");
}

void handleRootHtml() {
  static const char HTML_PAGE[] PROGMEM = R"HTML(<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Batangan Grid — Kapatagan + Eye Cam</title>
<style>
  body{font-family:system-ui,-apple-system,sans-serif;background:#0f172a;color:#e2e8f0;margin:0;padding:16px}
  .wrap{max-width:760px;margin:0 auto}
  .hdr{display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #334155;padding-bottom:10px;margin-bottom:14px}
  h1{font-size:1.15rem;margin:0;color:#fff}.sub{font-size:.8rem;color:#94a3b8}
  .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:10px;margin-bottom:14px}
  .card{background:#1e293b;border:1px solid #334155;border-radius:10px;padding:12px}
  .lbl{font-size:.75rem;color:#94a3b8;text-transform:uppercase;letter-spacing:.04em}
  .val{font-size:1.45rem;font-weight:700;margin-top:4px;color:#38bdf8}
  .badge{display:inline-block;padding:3px 9px;border-radius:999px;font-size:.78rem;font-weight:700;background:#14532d;color:#86efac}
  .warn{background:#7f1d1d;color:#fecaca;padding:8px 12px;border-radius:8px;margin-bottom:12px;display:none;font-size:.85rem}
  .btns{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:14px}
  button{border:0;border-radius:8px;padding:10px 16px;font-weight:700;cursor:pointer;font-size:.9rem}
  .b1{background:#2563eb;color:#fff}.b2{background:#475569;color:#fff}
  img{width:100%;border-radius:10px;border:1px solid #334155;background:#020617;min-height:180px;object-fit:contain}
</style></head>
<body><div class="wrap">
  <div class="hdr"><div><h1>Kapatagan Rain & Eye Cam</h1><div class="sub">38-Pin ESP32 (IO32/33) + Switched ESP32-CAM (IO25)</div></div><span id="band" class="badge">NORMAL</span></div>
  <div id="warn" class="warn"></div>
  <div class="grid">
    <div class="card"><div class="lbl">Rainfall Total</div><div id="mm" class="val">0.00 mm</div><div id="tips" class="sub">0 tips (0.20 mm/tip)</div></div>
    <div class="card"><div class="lbl">Rate (5m / 1m)</div><div id="rate" class="val">0.0 mm/h</div><div id="state" class="sub">Bucket: UNKNOWN</div></div>
    <div class="card"><div class="lbl">IR Sensors (L | R)</div><div id="ir" class="val">0 | 0</div><div id="camst" class="sub">CAM: IDLE</div></div>
    <div class="card"><div class="lbl">Latest Snapshot</div><div id="snaps" class="val">0</div><div id="caminfo" class="sub">No JPEG yet</div></div>
  </div>
  <div class="btns">
    <button class="b1" onclick="trig()">Take Snapshot (IO25 5V ON)</button>
    <button class="b2" onclick="rst()">Reset Rain Total</button>
  </div>
  <img id="pic" src="/latest.jpg" alt="Waiting for switched ESP32-CAM snapshot...">
</div>
<script>
let lastSnap = -1;
async function poll(){
  try{
    const r = await fetch('/api/status'); const d = await r.json();
    document.getElementById('mm').textContent = d.rain_mm.toFixed(2)+' mm';
    document.getElementById('tips').textContent = d.tips+' tips (82.17 cm² funnel)';
    document.getElementById('rate').textContent = d.rate_5m_mmh.toFixed(1)+' / '+d.rate_1m_mmh.toFixed(1)+' mm/h';
    document.getElementById('state').textContent = 'Bucket: '+d.bucket_state;
    document.getElementById('ir').textContent = d.prox_l+' | '+d.prox_r;
    document.getElementById('camst').textContent = 'CAM: '+d.cam_state;
    document.getElementById('snaps').textContent = d.cam_snapshots;
    document.getElementById('caminfo').textContent = d.cam_bytes ? ((d.cam_bytes/1024).toFixed(1)+' KB · '+d.cam_last_age_s+'s ago') : d.cam_reason;
    const b = document.getElementById('band'); b.textContent = d.band;
    b.style.background = d.band.includes('RED')?'#991b1b':d.band.includes('ORANGE')?'#9a3412':d.band.includes('YELLOW')?'#854d0e':'#14532d';
    let w=[]; if(d.jam_fault)w.push('Bucket Jammed in MID (>10s)'); if(d.align_fault)w.push('Both IR Active (>2s)');
    if(d.single_fallback)w.push('Single-Sensor Fallback Active'); if(d.cam_err!=='None')w.push('CAM: '+d.cam_err);
    const wb=document.getElementById('warn'); if(w.length){wb.style.display='block';wb.textContent=w.join(' | ');}else{wb.style.display='none';}
    if(d.cam_snapshots !== lastSnap && d.cam_bytes > 0){ lastSnap = d.cam_snapshots; document.getElementById('pic').src='/latest.jpg?t='+Date.now(); }
  }catch(e){}
}
async function trig(){ await fetch('/api/cam/trigger',{method:'POST'}); poll(); }
async function rst(){ if(confirm('Zero rainfall counter?')){ await fetch('/api/rain/reset',{method:'POST'}); poll(); } }
setInterval(poll, 1200); poll();
</script></body></html>)HTML";
  server.send_P(200, "text/html", HTML_PAGE);
}

// ============================================================================
// 8. Setup & Main Loop
// ============================================================================
void setup() {
  // Power safety FIRST: guarantee High-Side Camera Switch stays 0 mA OFF at boot
  pinMode(PIN_CAM_SW_5V, OUTPUT);
  digitalWrite(PIN_CAM_SW_5V, LOW);

  pinMode(PIN_STATUS_LED, OUTPUT);
  digitalWrite(PIN_STATUS_LED, LOW);
  pinMode(PIN_USER_BTN, INPUT_PULLUP);
  btnStableHigh = (digitalRead(PIN_USER_BTN) == HIGH);
  btnLastRawHigh = btnStableHigh;

  Serial.begin(115200);
  delay(200);
  Serial.println("\n=== Batangan Grid v3.0 — Kapatagan 38-Pin ESP32 + Switched Eye CAM ===");

  camJpegBuf = static_cast<uint8_t*>(malloc(MAX_JPEG_BYTES));
  if (!camJpegBuf) {
    Serial.println("[ERR] Failed to allocate 64 KB JPEG buffer!");
  }

  prefs.begin("kapatagan", false);
  uint32_t savedTips = prefs.getULong("tips", 0);
  unsigned long now = millis();
  rain.begin(savedTips, now);
  rain.lastNvsCommitMs = now;
  Serial.printf("[NVS] Restored rain total: %lu tips (%.2f mm)\n",
                static_cast<unsigned long>(rain.tipCount), rain.totalMm());

  WiFi.mode(WIFI_AP);
  WiFi.softAPConfig(IPAddress(192, 168, 4, 1), IPAddress(192, 168, 4, 1), IPAddress(255, 255, 255, 0));
  WiFi.softAP(AP_SSID, AP_PASS, AP_CHANNEL);
  Serial.printf("[WIFI] SoftAP '%s' Ch %u | IP: %s\n",
                AP_SSID, AP_CHANNEL, WiFi.softAPIP().toString().c_str());

  server.on("/", HTTP_GET, handleRootHtml);
  server.on("/api/status", HTTP_GET, handleStatusJson);
  server.on("/api/cam/trigger", HTTP_POST, handleManualTrigger);
  server.on("/api/rain/reset", HTTP_POST, handleRainReset);
  server.on("/latest.jpg", HTTP_GET, handleLatestJpg);
  server.on("/api/cam/upload", HTTP_POST, handleCamUploadDone, handleCamUploadChunk);
  server.begin();
  Serial.println("[HTTP] Server ready on http://192.168.4.1/");
}

void loop() {
  unsigned long now = millis();

  server.handleClient();
  rain.update(now);
  handleUserButton(now);
  updateCameraController(now);
  updateStatusLed(now);
  flushNvsIfNeeded(now);

  // Auto-trigger Eye CAM when rainfall rate reaches PAGASA Yellow (>= 7.5 mm/h)
  bool outOfRange = false;
  rain.pagasaBand(now, outOfRange);
  if (rain.effectiveRateMmPerHour(now) >= 7.5f && rain.pendingTipsForCam > 0) {
    rain.pendingTipsForCam = 0;
    triggerCameraCapture("Rain Advisory >= YELLOW (>=7.5 mm/h)", false, now);
  }

  if ((now - lastTelemetryMs) >= 2000UL) {
    lastTelemetryMs = now;
    Serial.printf("[STAT] Tips=%lu (%.2f mm) | Rate5m=%.1f mm/h | L=%d R=%d [%s] | CAM=%s | FreeHeap=%u B\n",
                  static_cast<unsigned long>(rain.tipCount),
                  rain.totalMm(),
                  rain.rateMmPerHour(300000UL, now),
                  rain.leftCh.stable ? 1 : 0,
                  rain.rightCh.stable ? 1 : 0,
                  RainGauge::stateName(rain.state),
                  camStateStr(camState),
                  static_cast<unsigned>(ESP.getFreeHeap()));
  }
}

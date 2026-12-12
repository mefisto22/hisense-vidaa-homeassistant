**Language / Nyelv: English · [Magyar](README.hu.md)**

# Hisense VIDAA TV → Home Assistant (modern firmware, local control)

A practical, no-cloud guide to controlling a **modern Hisense / VIDAA OS Smart TV**
(remote keys + app launching + volume/sources) from **Home Assistant**, including
the one gotcha that wastes everyone's afternoon: **which app's TLS client
certificate the TV actually accepts.**

This repo is **documentation + a helper script**. It ships **no** certificate, no
APK, and no keystore — you extract the certificate from an app you obtain
yourself, for a TV you own.

> Tested on a Hisense TV running VIDAA OS with UPnP `transport_protocol=3290`
> (the "modern" tier), Home Assistant 2026.12, integration
> [`stevene1919/vidaa`](https://github.com/stevene1919/vidaa) v3.6.2.

---

## TL;DR

1. Install the **VIDAA Smart TV** integration (`stevene1919/vidaa`) via HACS and
   restart Home Assistant.
2. Get the TLS client certificate from the **VIDAA Smart TV** Android app
   (`com.universal.remote.multi`) — **not** the RemoteNOW app — and turn it into a
   single `vidaa_client.pem` with [`extract_vidaa_cert.py`](extract_vidaa_cert.py).
3. Add the integration: enter the TV's IP → upload `vidaa_client.pem` → type the
   PIN shown on the TV.

Done. You get `media_player.*` and `remote.*` entities (plus picture/sound
controls, Wake-on-LAN, and status sensors).

---

## Why the usual guides fail on new TVs

Older VIDAA TVs let you talk to the on-TV MQTT broker (TCP **36669**) with the
fixed login `hisenseservice` / `multimqttservice`. Newer firmware locked that
down. On the **modern tier** (`transport_protocol >= 3290`) the broker demands:

- **mutual TLS** with a client certificate baked into the official mobile app, and
- **time-based credentials** (a per-connection, timestamped MQTT username/password).

The [`stevene1919/vidaa`](https://github.com/stevene1919/vidaa) integration already
implements all of the credential math and the PIN pairing — you just have to feed
it the **right certificate**. That's the part that trips people up.

### The certificate trap (MQTT code 135)

There are **two different Hisense remote apps**, each with a **different** client
certificate:

| App | Android package | Keystore in APK | Cert CN | Works on 3290+? |
|-----|-----------------|-----------------|---------|-----------------|
| **VIDAA Smart TV** | `com.universal.remote.multi` | `res/raw/client_mobile_android.p12` | `VidaaAppAndroidV01` | ✅ **Yes** |
| RemoteNOW | `com.universal.remote.ms` | `res/raw/remoteclientmobile.p12` | `remoteclientmobile` | ❌ No |

If you use the **RemoteNOW** certificate on a modern TV, the TLS handshake
succeeds but MQTT authentication is rejected with **reason code 135
(Not authorized)** — and the TV may flash *"Your TV model is no longer compatible
with the current version of our mobile app."* The fix is simply to use the
**VIDAA Smart TV** app's certificate instead.

---

## Step-by-step

### 1. Install the integration

HACS → search **"VIDAA Smart TV"** (`stevene1919/vidaa`) → install → **restart
Home Assistant**. (Or add `https://github.com/stevene1919/vidaa` as a custom
repository first.)

### 2. Extract the client certificate

You need the **VIDAA Smart TV** Android app package (`com.universal.remote.multi`).
Obtain it the way you obtain any Android app you use (e.g. from your own device,
or a reputable APK source). Then:

```bash
pip install cryptography
python3 extract_vidaa_cert.py /path/to/vidaa_app.apk
# -> writes vidaa_client.pem
```

The script finds `client_mobile_android.p12`, opens it with its documented
password, and writes a single **`vidaa_client.pem`** containing the certificate
and its unencrypted private key. Confirm it prints `CN=VidaaAppAndroidV01`.

> Prefer not to run the script? The integration can also take the raw `.apk`
> directly in its upload step and extract the certificate itself. The script is
> just the clean, minimal path that produces one small uploadable file.

### 3. Add the integration

**Settings → Devices & Services → Add Integration → "VIDAA Smart TV"**

1. **IP address** of the TV (brand/profile can stay **Auto**).
2. At the certificate step, **upload `vidaa_client.pem`**.
3. A **PIN** appears on the TV screen — type it into Home Assistant.

You should now have a `media_player` and a `remote` entity for the TV.

---

## If the PIN never appears

- **Close the VIDAA app on your phone.** The TV's broker allows only one remote
  session at a time.
- **Accept Smart / Connected Services on the TV**
  (*Settings → System / Support → Terms & Conditions / Smart Services*). VIDAA OS
  suppresses the pairing-PIN popup when connected services are disabled.
- **Check the TV clock.** The credentials are time-based; if the TV's clock drifts
  more than ~120 s from real time, pairing is rejected. *Settings → System →
  Time/Date*, then reboot. (The integration auto-reads the TV's clock from its
  UPnP `Date:` header on port 38400 and compensates, so this is rarely the issue.)

---

## What you get

The integration exposes a full device. On the test TV ("Hálószoba") it created,
among others:

- `media_player.<tv>_tv` — power, volume/mute, **source & app selection**
- `remote.<tv>_tv` — send **any** remote key
- `select.<tv>_tv_picture_mode`, `select.<tv>_tv_sound_mode`
- `number.<tv>_tv_brightness` / `_backlight` / `_contrast`
- `switch.<tv>_tv_audio_only`
- `sensor.<tv>_tv_active_app`, `_active_source`, `_session_status`, `_clock_drift`
- `binary_sensor.<tv>_tv_mqtt_connection`, `_in_use`, `_authentication_problem`
- Diagnostic buttons: **Sync TV Clock**, **Force Reconnect**,
  **Start Re-authentication**, **Probe Capabilities**

App launching works through the `media_player` source list (enable
"include apps in sources"), and anything else via `remote.send_command`.

---

## How to find your TV's firmware tier

```bash
curl -s http://<TV_IP>:38400/MediaServer/rendererdevicedesc.xml | grep -o 'transport_protocol=[0-9]*'
```

- `>= 3290` → modern tier, needs the VIDAA app certificate (this guide).
- `< 3290` → older firmware; the legacy static integrations
  ([`sehaas/ha_hisense_tv`](https://github.com/sehaas/ha_hisense_tv),
  [`Krazy998/mqtt-hisensetv`](https://github.com/Krazy998/mqtt-hisensetv)) may work
  without a certificate.

---

## Credits

- **[`stevene1919/vidaa`](https://github.com/stevene1919/vidaa)** — the Home
  Assistant integration that does the real work (credential algorithm, PIN
  pairing, entities). This repo is only a guide + helper around it.
- The broader VIDAA reverse-engineering community (nikagl, Krazy998 and others)
  whose work decoded the MQTT protocol.

## Legal / scope

This guide is for controlling a TV **you own**, on your **local network**, with
no cloud dependency. It distributes **no** Hisense software, APK, keystore, or
certificate — you extract the certificate yourself from an app you have obtained,
for your own device. The certificate and app remain the property of their owner.

## License

[MIT](LICENSE) for the files in this repository (the guide and the helper script).
It does not grant any rights over Hisense/VIDAA software or certificates.

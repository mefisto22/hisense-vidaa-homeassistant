**Nyelv / Language: [English](README.md) · Magyar**

# Hisense VIDAA TV → Home Assistant (modern firmware, helyi vezérlés)

Gyakorlati, felhő nélküli útmutató egy **modern Hisense / VIDAA OS Smart TV**
helyi vezérléséhez **Home Assistantból** (távkódok + alkalmazásindítás +
hangerő/források), beleértve azt az egy buktatót, ami mindenkinek elviszi a
délutánját: **melyik alkalmazás TLS kliens-tanúsítványát fogadja el a TV.**

Ez a repó **leírás + segédszkript**. **Nem** tartalmaz tanúsítványt, APK-t vagy
keystore-t — a tanúsítványt magadnak nyered ki egy appból, amit te szerzel be, a
saját TV-dhez.

> Tesztelve: Hisense TV, VIDAA OS, UPnP `transport_protocol=3290` (a „modern"
> szint), Home Assistant 2026.12, [`stevene1919/vidaa`](https://github.com/stevene1919/vidaa)
> integráció v3.6.2.

---

## Röviden

1. Telepítsd a **VIDAA Smart TV** integrációt (`stevene1919/vidaa`) HACS-ből, és
   indítsd újra a Home Assistantot.
2. Nyerd ki a TLS kliens-tanúsítványt a **VIDAA Smart TV** Android appból
   (`com.universal.remote.multi`) — **ne** a RemoteNOW appból —, és készíts belőle
   egyetlen `vidaa_client.pem`-et a [`extract_vidaa_cert.py`](extract_vidaa_cert.py)
   szkripttel.
3. Add hozzá az integrációt: TV IP-címe → `vidaa_client.pem` feltöltése → a TV-n
   megjelenő PIN beírása.

Kész. Megkapod a `media_player.*` és `remote.*` entitásokat (plusz kép/hang
beállítások, Wake-on-LAN és állapot-szenzorok).

---

## Miért nem működnek a szokásos útmutatók az új TV-ken

A régebbi VIDAA TV-knél a beépített MQTT brokerrel (TCP **36669**) a fix
`hisenseservice` / `multimqttservice` loginnal lehetett beszélni. Az újabb
firmware ezt lezárta. A **modern szinten** (`transport_protocol >= 3290`) a broker
ezeket követeli:

- **kölcsönös TLS** a hivatalos mobilappba épített kliens-tanúsítvánnyal, és
- **időalapú hitelesítés** (kapcsolatonként, időbélyeggel generált MQTT
  felhasználónév/jelszó).

A [`stevene1919/vidaa`](https://github.com/stevene1919/vidaa) integráció a teljes
hitelesítési matekot és a PIN-es párosítást már megvalósítja — neked csak a
**helyes tanúsítványt** kell megadnod. Pontosan ez az, amin mindenki elvérzik.

### A tanúsítvány-csapda (MQTT 135-ös kód)

**Két különböző Hisense távirányító app** létezik, mindegyikben **más**
kliens-tanúsítvány:

| App | Android csomag | Keystore az APK-ban | Cert CN | Működik 3290+ TV-n? |
|-----|-----------------|---------------------|---------|---------------------|
| **VIDAA Smart TV** | `com.universal.remote.multi` | `res/raw/client_mobile_android.p12` | `VidaaAppAndroidV01` | ✅ **Igen** |
| RemoteNOW | `com.universal.remote.ms` | `res/raw/remoteclientmobile.p12` | `remoteclientmobile` | ❌ Nem |

Ha a **RemoteNOW** tanúsítványát használod egy modern TV-n, a TLS kézfogás még
sikerül, de az MQTT hitelesítést a TV **135-ös kóddal (Not authorized)**
elutasítja — és a TV felvillanthatja: *„Az Ön TV-modellje már nem kompatibilis
mobilalkalmazásunk jelenlegi verziójával."* A megoldás egyszerűen a **VIDAA Smart
TV** app tanúsítványa.

---

## Lépésről lépésre

### 1. Integráció telepítése

HACS → keresd a **„VIDAA Smart TV"**-t (`stevene1919/vidaa`) → telepítés →
**Home Assistant újraindítása**. (Vagy előbb add hozzá egyéni repóként a
`https://github.com/stevene1919/vidaa` címet.)

### 2. A kliens-tanúsítvány kinyerése

Szükséged lesz a **VIDAA Smart TV** Android app csomagjára
(`com.universal.remote.multi`). Szerezd be úgy, ahogy bármelyik Android appot
használni szoktad (pl. a saját eszközödről, vagy megbízható APK-forrásból). Aztán:

```bash
pip install cryptography
python3 extract_vidaa_cert.py /eleresi/ut/vidaa_app.apk
# -> létrejön a vidaa_client.pem
```

A szkript megtalálja a `client_mobile_android.p12`-t, kinyitja a dokumentált
jelszavával, és egyetlen **`vidaa_client.pem`**-et ír ki, amely tartalmazza a
tanúsítványt és a titkosítatlan privát kulcsot. Ellenőrizd, hogy
`CN=VidaaAppAndroidV01`-et ír ki.

> Nem akarod futtatni a szkriptet? Az integráció a nyers `.apk`-t is elfogadja a
> feltöltési lépésben, és maga kinyeri belőle a tanúsítványt. A szkript csak a
> letisztult, minimális út, ami egyetlen kis feltölthető fájlt ad.

### 3. Az integráció hozzáadása

**Beállítások → Eszközök és szolgáltatások → Integráció hozzáadása → „VIDAA Smart TV"**

1. A TV **IP-címe** (a márka/profil maradhat **Auto**).
2. A tanúsítvány-lépésnél **töltsd fel a `vidaa_client.pem`-et**.
3. A TV képernyőjén megjelenik egy **PIN** — írd be a Home Assistantba.

Ezután lesz egy `media_player` és egy `remote` entitásod a TV-hez.

---

## Ha a PIN nem jelenik meg

- **Zárd be teljesen a telefonos VIDAA appot.** A TV brokere egyszerre csak egy
  távirányító-sessiont enged.
- **Fogadd el a Smart / Connected Services-t a TV-n**
  (*Beállítások → Rendszer / Támogatás → Felhasználási feltételek / Smart
  szolgáltatások*). A VIDAA OS elnyomja a PIN-popupot, ha ezek ki vannak kapcsolva.
- **Ellenőrizd a TV óráját.** A hitelesítés időalapú; ha a TV órája ~120 mp-nél
  többet tér el a valós időtől, a párosítás elutasításra kerül. *Beállítások →
  Rendszer → Idő/Dátum*, majd indítsd újra a TV-t. (Az integráció a TV UPnP
  `Date:` fejlécéből, a 38400-as porton, automatikusan beolvassa a TV óráját és
  korrigál, úgyhogy ez ritkán gond.)

---

## Mit kapsz

Az integráció egy teljes eszközt hoz létre. A teszt-TV-n („Hálószoba") többek
között ezeket:

- `media_player.<tv>_tv` — be/ki, hangerő/némítás, **forrás- és appválasztás**
- `remote.<tv>_tv` — **bármilyen** távkód küldése
- `select.<tv>_tv_picture_mode`, `select.<tv>_tv_sound_mode`
- `number.<tv>_tv_brightness` / `_backlight` / `_contrast`
- `switch.<tv>_tv_audio_only`
- `sensor.<tv>_tv_active_app`, `_active_source`, `_session_status`, `_clock_drift`
- `binary_sensor.<tv>_tv_mqtt_connection`, `_in_use`, `_authentication_problem`
- Diagnosztikai gombok: **Sync TV Clock**, **Force Reconnect**,
  **Start Re-authentication**, **Probe Capabilities**

Az appindítás a `media_player` forráslistáján keresztül megy (kapcsold be az
„include apps in sources" opciót), minden más pedig a `remote.send_command`-dal.

---

## Hogyan derítsd ki a TV firmware-szintjét

```bash
curl -s http://<TV_IP>:38400/MediaServer/rendererdevicedesc.xml | grep -o 'transport_protocol=[0-9]*'
```

- `>= 3290` → modern szint, a VIDAA app tanúsítványa kell (ez az útmutató).
- `< 3290` → régebbi firmware; a legacy statikus integrációk
  ([`sehaas/ha_hisense_tv`](https://github.com/sehaas/ha_hisense_tv),
  [`Krazy998/mqtt-hisensetv`](https://github.com/Krazy998/mqtt-hisensetv))
  tanúsítvány nélkül is működhetnek.

---

## Köszönet

- **[`stevene1919/vidaa`](https://github.com/stevene1919/vidaa)** — a Home
  Assistant integráció, ami a tényleges munkát végzi (hitelesítési algoritmus,
  PIN-párosítás, entitások). Ez a repó csak egy útmutató + segéd köré.
- A tágabb VIDAA reverse-engineering közösség (nikagl, Krazy998 és mások),
  akiknek a munkája megfejtette az MQTT protokollt.

## Jogi háttér / hatókör

Ez az útmutató egy **saját tulajdonú** TV **helyi hálózaton** történő, felhő
nélküli vezérléséről szól. **Nem** terjeszt Hisense szoftvert, APK-t, keystore-t
vagy tanúsítványt — a tanúsítványt magad nyered ki egy appból, amelyet beszereztél,
a saját eszközödhöz. A tanúsítvány és az app a tulajdonosuk tulajdona marad.

## Licenc

[MIT](LICENSE) a repó fájljaira (az útmutató és a segédszkript). Nem ad semmilyen
jogot a Hisense/VIDAA szoftverhez vagy tanúsítványokhoz.

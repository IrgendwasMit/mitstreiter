# Einrichtung: Google Health → Mitstreiter

Einmalig, ca. 20–30 Minuten, am besten am Computer. Zugangsdaten gehören
**nur** in Google Cloud und in GitHub Secrets – nie in einen Chat.

## 1. Google-Cloud-Projekt

1. <https://console.cloud.google.com> → oben Projektauswahl → **Neues Projekt** → Name `Mitstreiter`.
2. **APIs & Dienste → Bibliothek**: „Google Health API“ suchen → **Aktivieren**. Dasselbe für „Google Drive API“.
3. **Google Auth Platform** (bzw. „OAuth-Zustimmungsbildschirm“):
   - App-Name `Mitstreiter`, deine Gmail als Support- und Kontakt-Mail.
   - **Zielgruppe**: Nutzertyp **Extern**. Unter „Testnutzer“ deine Gmail-Adresse hinzufügen.
   - **Datenzugriff → Bereiche hinzufügen**: nach „Google Health API“ filtern und anhaken
     - `.../auth/googlehealth.activity_and_fitness.readonly`
     - `.../auth/googlehealth.health_metrics_and_measurements.readonly`
     - `.../auth/googlehealth.sleep.readonly`
     
     und zusätzlich `.../auth/drive.file` (Google Drive API). Speichern.
4. **Clients → Client erstellen**: Typ **Webanwendung**, Name `Mitstreiter Sync`.
   Autorisierte Weiterleitungs-URIs:
   - `https://developers.google.com/oauthplayground`
   - `https://www.google.com`
   
   Client-ID und Clientschlüssel anzeigen lassen (gleich in Schritt 3 gebraucht).
5. **Zielgruppe → App veröffentlichen** („In Produktion“). Sonst läuft die Anmeldung nach 7 Tagen ab.
   Die App bleibt unverifiziert – für dich allein ist das in Ordnung.

## 2. Google-Health-App

Einmal in der Google-Health-App auf dem Handy angemeldet sein (ist bei dir der Fall).

## 3. Anmelde-Schlüssel (Refresh Token) holen

1. <https://developers.google.com/oauthplayground> öffnen.
2. Zahnrad oben rechts → **Use your own OAuth credentials** anhaken → Client-ID und Clientschlüssel eintragen.
3. Links unten ins Feld „Input your own scopes“ einfügen (eine Zeile, mit Leerzeichen getrennt):
   ```
   https://www.googleapis.com/auth/googlehealth.activity_and_fitness.readonly https://www.googleapis.com/auth/googlehealth.health_metrics_and_measurements.readonly https://www.googleapis.com/auth/googlehealth.sleep.readonly https://www.googleapis.com/auth/drive.file
   ```
4. **Authorize APIs** → mit deinem Google-Konto anmelden. Warnung „Google hat diese App nicht überprüft“:
   **Erweitert → Weiter zu Mitstreiter (unsicher)**. Alle Häkchen setzen → Weiter.
5. **Exchange authorization code for tokens** → den Wert **Refresh token** kopieren.
   Steht dort zusätzlich „refresh token expires in …“ mit ca. 7 Tagen, ist die App noch nicht veröffentlicht (Schritt 1.5).

## 4. GitHub Secrets

Repo → **Settings → Secrets and variables → Actions → New repository secret**, drei Stück:

| Name | Wert |
|---|---|
| `GOOGLE_CLIENT_ID` | Client-ID aus 1.4 |
| `GOOGLE_CLIENT_SECRET` | Clientschlüssel aus 1.4 |
| `GOOGLE_REFRESH_TOKEN` | Refresh Token aus 3.5 |

## 5. Testlauf

Repo → **Actions → Google Health abrufen → Run workflow** (Haken bei „debug“ setzen).
Danach liegt in deinem Google Drive die Datei `mitstreiter-health.json`.
Ab dann läuft der Abruf jeden Morgen automatisch (ca. 6:20, 7:20, 8:50 Uhr).

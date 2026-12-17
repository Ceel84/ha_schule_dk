# ha_schule_dk

[English version](README.en.md)

Home-Assistant-Integration für den Vertretungsplan von **schule.dk**.

Die Integration meldet sich mit deinem schule.dk-Zugang an, lädt einmal pro Stunde den
Stundenplan deiner Kinder und legt für jedes Kind zwei Sensoren an: Plan der aktuellen
Woche und Plan der nächsten Woche. Eine eigene Dashboard-Karte zeigt den Plan als
Tabelle.

> Inoffizielles Projekt. Es gehört nicht zu schule.dk.

**Direkt in Home Assistant öffnen:**
[ha_schule_dk in HACS öffnen](https://my.home-assistant.io/redirect/hacs_repository/?owner=Ceel84&repository=ha_schule_dk&category=integration)

Der Link öffnet das Repository in HACS. Wenn du das Repository noch nicht
hinzugefügt hast, bietet Home Assistant an, es als benutzerdefiniertes Repository
hinzuzufügen.

## Funktionen

- Anmeldung mit Benutzername und Passwort über den HA-Dialog (keine Zugangsdaten in
  `secrets.yaml` oder in der Konfiguration).
- Schule im Dialog auswählen. Die Liste kommt live von schule.dk.
- Kinder nach dem Login aus dem Konto auswählen.
- Zwei Sensoren pro Kind: Plan der aktuellen Woche und Plan der nächsten Woche.
- Eigene Dashboard-Karte `schule-dk-plan-card` mit Tabelle und Einstellmöglichkeiten.
  Die Karte wird von der Integration automatisch geladen.
- Kürzel im Plan umwandeln: Fächer (z. B. `MA` → `Mathe`) und Lehrer
  (z. B. `Fy` → `Frau Yilmaz`).
- Fächer in der Karte per Klick aus- und einblenden.
- Farben für Vertretungen (`!...!`) und normale Fächer einstellen.
- Automatische Aktualisierung jede Stunde.
- Anmeldung erneuern (Reauth), wenn das Passwort geändert wurde oder abgelaufen ist.
- Kinder später bearbeiten, ohne die Integration neu einzurichten.

## Voraussetzungen

- Home Assistant (aktuelle Version).
- Ein Eltern-Konto bei schule.dk mit Zugang zum Vertretungsplan.
- Kein Zwei-Faktor-Login. Die Integration kann die Zwei-Faktor-Anmeldung nicht
  abschließen.

## Installation

### Variante 1: HACS (benutzerdefiniertes Repository)

Voraussetzung: HACS ist in Home Assistant installiert.

1. Öffne **HACS** und gehe zu **Integrationen**.
2. Klicke oben rechts auf die **drei Punkte** und wähle
   **Benutzerdefinierte Repositories**.
3. Trage diese URL ein: `https://github.com/Ceel84/ha_schule_dk`
4. Wähle als Kategorie **Integration**.
5. Klicke auf **Hinzufügen**.
6. Suche in HACS nach **ha_schule_dk** und installiere die Integration.
7. Starte Home Assistant neu.
8. Öffne **Einstellungen → Geräte & Dienste → Integration hinzufügen** und suche nach
   **ha_schule_dk**.

Alternativ kannst du den Link oben nutzen: Er öffnet das Repository direkt in
Home Assistant und bietet das Hinzufügen als benutzerdefiniertes Repository an.

### Variante 2: Zip-Datei

1. Lade `ha_schule_dk.zip` aus diesem Repository herunter.
2. Entpacke die Datei. Du erhältst den Ordner `ha_schule_dk`.
3. Kopiere den Ordner nach `/config/custom_components/`. Der Pfad muss danach so
   aussehen: `/config/custom_components/ha_schule_dk/manifest.json`.
4. Starte Home Assistant neu.
5. Öffne **Einstellungen → Geräte & Dienste → Integration hinzufügen** und suche nach
   **ha_schule_dk**.

### Variante 3: Dateien von Hand

1. Lege den Ordner `/config/custom_components/ha_schule_dk/` an.
2. Kopiere alle Dateien aus dem Stamm dieses Repositories hinein:
   `__init__.py`, `api.py`, `config_flow.py`, `const.py`, `coordinator.py`,
   `frontend.py`, `manifest.json`, `plan.py`, `sensor.py`, `strings.json`, den Ordner
   `frontend/` und den Ordner `translations/`.
3. Starte Home Assistant neu.
4. Füge die Integration wie oben beschrieben hinzu.

## Einrichtung

### Schritt 1: Schule und Zugang

![Dialog schule.dk Zugang](docs/einrichtung-schule.png)

1. Wähle deine **Schule** aus der Liste.
2. Gib deinen **Benutzernamen** und dein **Passwort** ein.
3. Klicke auf **OK**.

Die Integration prüft die Anmeldung und lädt danach die Kinder aus deinem Konto.

### Schritt 2: Kinder auswählen

![Dialog Kinder](docs/einrichtung-kinder.png)

Wähle die Kinder aus, die hinzugefügt werden sollen, und klicke auf **OK**.

Danach ist die Einrichtung fertig. Für jedes gewählte Kind entstehen zwei Sensoren (aktuelle und nächste Woche).

## Sensoren

Jedes Kind bekommt zwei Sensoren:

- `Stundenplan <Name> (Aktuelle Woche)`, zum Beispiel
  `Stundenplan Max Mustermann (Aktuelle Woche)`
- `Stundenplan <Name> (Nächste Woche)`, zum Beispiel
  `Stundenplan Max Mustermann (Nächste Woche)`

- **Zustand:** `aktualisiert`
- **Icon:** `mdi:calendar-clock`
- **Gerät:** ein Dienst-Gerät `schule.dk` pro Konto

### Attribute

| Attribut | Bedeutung |
| --- | --- |
| `kind` | Anzeigename des Kindes, z. B. `Max Mustermann` |
| `schule` | Name der Schule aus dem Portal |
| `rows` | Liste der Schulstunden der Woche (aktuell oder nächste Woche) |
| `last_update` | Zeitpunkt des letzten Abrufs, z. B. `2026-12-16 14:55:13.856200` |

### Aufbau von `rows`

Jede Zeile steht für eine Schulstunde (Pausen werden übersprungen):

| Feld | Bedeutung |
| --- | --- |
| `time` | Stundennummer, z. B. `1.` |
| `start` | Startzeit, z. B. `07:40` |
| `end` | Endzeit, z. B. `08:25` |
| `cells` | Liste mit fünf Zellen: Montag bis Freitag |
| `subject_changes` | Objekt für Fachänderungen (derzeit immer leer) |

Eine Zelle enthält den Text aus dem Plan. Mehrere Zeilen stehen untereinander,
getrennt durch einen Zeilenumbruch. Eine leere Zelle bedeutet: keine Stunde.

Beispiel für einen Sensor:

```yaml
kind: Max Mustermann
schule: Beispielschule
rows:
  - time: "1."
    start: "07:40"
    end: "08:25"
    cells:
      - "!---!"
      - ""
      - "Mathe\n204\nMü"
      - ""
      - ""
    subject_changes: {}
last_update: "2026-12-16 14:55:13.856200"
```

### Zeichen im Plan

- `!---!` bedeutet: Die Stunde fällt aus.
- Text zwischen Ausrufezeichen, z. B. `!Mathe 204 Mü!`, bedeutet: Änderung.
- Ferien und Veranstaltungen stehen als Text in der Zelle.

## Dashboard-Karte

Die Integration bringt eine eigene Karte für das Dashboard mit. Du musst keine
eigene Datei anlegen und keine Ressource in Home Assistant eintragen. Die Karte lädt
sich automatisch, sobald die Integration eingerichtet ist.

### Karte hinzufügen

1. Öffne dein Dashboard und klicke auf **Bearbeiten**.
2. Klicke auf **Karte hinzufügen**.
3. Suche nach **schule.dk Stundenplan** und wähle die Karte aus.
4. Wähle den **Sensor** eines Kindes aus, zum Beispiel
   `sensor.stundenplan_max_mustermann_aktuelle_woche`.
5. Stelle die Anzeige nach Wunsch ein und klicke auf **Speichern**.

Wenn die Karte nach der Installation oder einem Update nicht in der Liste erscheint,
starte Home Assistant neu und lade die Seite im Browser neu (`Strg` + `F5`).

### YAML-Beispiel

```yaml
type: custom:schule-dk-plan-card
entity: sensor.stundenplan_max_mustermann_aktuelle_woche
title: Stundenplan Max Mustermann
show_times: true
compact: false
hide_empty_days: false
change_color: red
normal_color: green
subjects:
  MA: Mathe
  D: Deutsch
  EN: Englisch
teachers:
  Fy: Frau Yilmaz
  Ru: Herr Rupp
```

### Einstellungen

| Einstellung | Standard | Bedeutung |
| --- | --- | --- |
| `entity` | (Pflicht) | Sensor eines Kindes, z. B. `sensor.stundenplan_max_mustermann_aktuelle_woche` |
| `title` | Name des Kindes | Überschrift der Karte |
| `show_times` | `true` | Spalte mit Stunde und Uhrzeit anzeigen |
| `compact` | `false` | Kleine Schrift und wenig Abstand |
| `hide_empty_days` | `false` | Tage ohne Einträge in dieser Woche ausblenden |
| `change_color` | `red` | Farbe für Einträge mit `!...!` (Vertretungen) |
| `normal_color` | `green` | Farbe für Einträge ohne `!...!` (normale Fächer) |
| `subjects` | leer | Zuordnung Kürzel → Fachname, z. B. `MA: Mathe` |
| `teachers` | leer | Zuordnung Kürzel → Name, z. B. `Fy: Frau Yilmaz` |

Die Karte zeigt Spalten von Montag bis Freitag und eine Zeile pro Schulstunde.
Jede Zelle zeigt den Text aus dem Plan. Bei schmalen Bildschirmen kannst du die
Tabelle seitlich verschieben.

### Kürzel umwandeln

Mit `subjects` wandelst du Fächer-Kürzel um, mit `teachers` Lehrer-Kürzel. Die
Zuordnung gilt für den ganzen Zelltext:

- Steht das Kürzel allein in einer Zeile, ersetzt die Karte die ganze Zeile.
- Steht das Kürzel in einer Zeile mit mehreren Wörtern, ersetzt die Karte nur das
  Kürzel. Das funktioniert auch bei Änderungen mit Ausrufezeichen, z. B. `!MA!`.
- Groß- und Kleinschreibung spielt keine Rolle.
- Wenn ein Kürzel in beiden Listen steht, gilt die Zuordnung aus `subjects`.

Im Karteneditor trägst du die Zuordnung in die Felder **Fächer** und **Lehrer** ein.
Schreibe pro Zeile ein Kürzel und den Namen, getrennt durch `=` oder `:`, zum
Beispiel:

```text
MA = Mathe
D = Deutsch
```

Leere Zeilen und Zeilen mit `#` am Anfang werden ignoriert.

### Fächer ausblenden

Über der Tabelle zeigt die Karte alle Fächer der Woche als Schaltflächen. Klicke auf
ein Fach, um es auszublenden. Ein ausgeblendetes Fach ist durchgestrichen und
schwächer dargestellt. Klicke erneut darauf, um es wieder einzublenden.

Die Auswahl wird im Browser gespeichert und gilt nur für diese Karte auf diesem
Gerät. Das Fach wird anhand der ersten Zeile einer Zelle erkannt, zum Beispiel
`Mathe` in `Mathe / 204 / Mü` oder `Mathe` in `!Mathe 204 Mü!`.

### Farben

Die Karte füllt jede Zelle mit einer Farbe:

- Einträge mit `!...!` (Vertretungen und Ausfälle) bekommen `change_color`.
  Standard ist `red`.
- Einträge ohne `!...!` (normale Fächer) bekommen `normal_color`.
  Standard ist `green`.

Gib eine CSS-Farbe an, zum Beispiel `red`, `green`, `#ff0000` oder `rgb(255, 0, 0)`.
Die Schriftfarbe passt sich automatisch an, damit der Text lesbar bleibt.

Wenn der Sensor nicht verfügbar ist oder keine Einträge hat, zeigt die Karte eine
kurze Meldung.

## Kinder bearbeiten

1. Öffne **Einstellungen → Geräte & Dienste**.
2. Klicke bei **ha_schule_dk** auf **Konfigurieren**.
3. Wähle die Kinder neu aus und klicke auf **OK**.

Die Integration lädt danach neu. Die Sensoren bereits eingerichteter Kinder behalten
ihre ID.

## Anmeldung erneuern

Wenn das Passwort nicht mehr stimmt, zeigt Home Assistant eine Meldung zur erneuten
Anmeldung. Klicke darauf und gib Benutzername und Passwort neu ein.

## Aktualisierung

Die Integration fragt schule.dk einmal pro Stunde ab. Das entspricht dem Zeitplan
`cron(0 * * * *)` des ursprünglichen Skripts. Bei jedem Abruf werden die aktuelle
Woche (`offset=0`) und die nächste Woche (`offset=1`) geladen.

Wenn der Plan für ein Kind nicht geladen werden kann, behält der Sensor die Daten
vom letzten erfolgreichen Abruf. Wenn kein Kind geladen werden kann, zeigt der Sensor
den Fehler in Home Assistant an.

## Fehlerbehebung

| Meldung | Ursache und Lösung |
| --- | --- |
| Anmeldung fehlgeschlagen | Benutzername oder Passwort ist falsch. Prüfe beide Eingaben. |
| Verbindung zu schule.dk fehlgeschlagen | Prüfe die Schule und dein Netzwerk. |
| Die Schulliste konnte nicht geladen werden | Prüfe dein Netzwerk und versuche es erneut. |
| In diesem Konto wurden keine Kinder gefunden | Nutze ein Eltern-Konto. |
| Zwei-Faktor-Anmeldung aktiv | Schalte die Zwei-Faktor-Anmeldung ab oder nutze ein Konto ohne sie. |
| Wähle mindestens ein Kind aus | Setze mindestens einen Haken. |

### Umbenennung von `schule_dk`

Frühere Versionen hießen `schule_dk`. Wenn du diese Version installiert hattest:

1. Entferne den alten Ordner `/config/custom_components/schule_dk/`.
2. Lösche den alten Eintrag in Home Assistant unter **Geräte & Dienste**.
3. Installiere `ha_schule_dk` wie oben beschrieben und richte es neu ein.

## Dateien im Repository

| Datei | Inhalt |
| --- | --- |
| `__init__.py` | Einrichtung und Neuladen der Integration |
| `api.py` | Zugriff auf schule.dk (Login, Kinder, Stundenzeiten, Plan) |
| `config_flow.py` | Dialoge für Einrichtung, Kinder und Anmeldung |
| `const.py` | Schlüssel, Adressen und Abfrageintervall |
| `coordinator.py` | Stündlicher Abruf für aktuelle und nächste Woche, Fehlerbehandlung |
| `frontend.py` | Lädt die Dashboard-Karte in Home Assistant |
| `frontend/schule-dk-plan-card.js` | Dashboard-Karte für die Tabellenansicht |
| `plan.py` | Umwandlung des Plans in das Format von `rows` |
| `sensor.py` | Sensoren und Attribute |
| `manifest.json` | Metadaten der Integration |
| `hacs.json` | Metadaten für HACS |
| `strings.json`, `translations/` | Texte für die Dialoge (Deutsch und Englisch) |
| `ha_schule_dk.zip` | Fertiges Archiv für die Installation |
| `docs/` | Screenshots für diese Anleitung |
| `README.md`, `README.en.md` | Anleitung auf Deutsch und Englisch |

## Hinweise und Grenzen

- Die Integration nutzt die gleichen Schnittstellen wie die Webseite von schule.dk.
  Änderungen an schule.dk können die Integration brechen.
- `subject_changes` ist derzeit immer leer.
- Die Zwei-Faktor-Anmeldung wird nicht unterstützt.
- Es werden nur die aktuelle und die nächste Woche und nur der Vertretungsplan geladen.

## Version

Aktuelle Version: **1.4.0**

Die Version folgt dem Schema `MAJOR.MINOR.PATCH`:

- `PATCH` (z. B. 1.0.0 → 1.0.1): Fehlerbehebungen und kleine Änderungen.
- `MINOR` (z. B. 1.0.0 → 1.1.0): neue Funktionen, weiterhin kompatibel.
- `MAJOR` (z. B. 1.0.0 → 2.0.0): große Änderungen, die nicht kompatibel sind.

# Mitstreiter

Persönlicher Trainings- und Erholungs-Coach: Recovery-Score, Achilles-Sperre,
Halbmarathon-Plan, Fitness-Age, Ernährung und Claude als Coach.

- `app/index.html` – die App (läuft als Claude-Artifact)
- `scripts/sync.py` – holt jeden Morgen Werte aus der Google-Health-API und legt sie als
  `mitstreiter-health.json` in Google Drive ab
- `.github/workflows/sync.yml` – Zeitplan für den Abruf (GitHub Actions)
- `docs/EINRICHTUNG.md` – einmalige Einrichtung von Google Cloud und GitHub Secrets

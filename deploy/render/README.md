# Render deployment

The public demo runs on Render's free web service, built from this repository:

- Runtime: Docker
- Dockerfile path: `deploy/render/Dockerfile`
- Plan: Free (512 MB RAM, spins down after 15 minutes idle)
- Environment: `AIRM0X_SECRET_KEY` set in the Render dashboard (never in this repo), `AIRM0X_ALLOW_REGISTRATION=1`

The free instance has an ephemeral disk: the SQLite database, uploaded datasets and
checkpoints reset on every deploy or restart. Nothing else differs from the source tree.

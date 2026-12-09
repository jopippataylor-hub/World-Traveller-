# World Choice Map — Streamlit + Supabase

Students open a shared Streamlit URL, click anywhere on a world map, add a nickname/group label and optional reason, and submit a destination pin. Everyone in the same map room sees submitted pins appear after the next refresh (default: about 3 seconds).

## Privacy and access note

This app shares **chosen destinations**, not students' live physical locations. Ask participants to use nicknames or group names, not full names. Do not enter home addresses, contact details, or other private information.

The included database policies are a simple public classroom-demo setup: anyone who can reach the app can read and add pins. The room label filters the display but is **not a password or a security boundary**. For a private school deployment, ask school IT to add authentication and proper access controls before using this with students.

## 1. Set up Supabase

1. Create a project at https://supabase.com/.
2. In Supabase, open **SQL Editor**.
3. Copy and run all of `supabase_setup.sql`.
4. Open **Project Settings → API** and copy the Project URL and public `anon` key. Do not use the `service_role` key.

## 2. Deploy on Streamlit Community Cloud

1. Create a GitHub repository and upload `app.py`, `requirements.txt`, and `supabase_setup.sql`.
2. Go to https://share.streamlit.io/ and sign in with GitHub.
3. Choose **Create app**, select your repository, branch, and `app.py`.
4. Open the app's **Settings → Secrets** and add:

```toml
SUPABASE_URL = "https://YOUR-PROJECT.supabase.co"
SUPABASE_ANON_KEY = "YOUR-SUPABASE-ANON-KEY"
```

5. Deploy and share the Streamlit URL with the class.
6. Everyone must enter the same Map room label (default: `world-trip`).

## 3. Optional local test

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
```

Create `.streamlit/secrets.toml` with the same two settings, then run:

```bash
streamlit run app.py
```

## Live updates

The app polls Supabase every few seconds. This is near-live refresh rather than a persistent WebSocket subscription. A new pin should appear for other participants within the configured refresh interval.

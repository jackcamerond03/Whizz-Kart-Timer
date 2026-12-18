# Whizz Kart Timer

A shared countdown timer for track sessions. Marshals upstairs control it; reception
downstairs sees the same big clock live. Default session length is 20 minutes.

## Use
- Marshals: open the app URL, use Start / Pause / Reset, or adjust time with ±1 / ±5 min.
- Reception: open `https://<your-app>.streamlit.app/?display=1` for a controls-free screen
  (flashes at zero).

## Run locally
    pip install -r requirements.txt
    streamlit run app.py
Other devices on the same network can open `http://<this-pc-ip>:8501`.

## Deploy (Streamlit Community Cloud)
1. Push this folder to a GitHub repo.
2. Go to https://share.streamlit.io, click **Create app**, pick the repo, branch `main`, file `app.py`.
3. Deploy, then share the URL.

## Notes
- Timer state is held in the app's memory. If the app restarts or goes to sleep
  (free apps sleep after inactivity) the timer resets to 20:00. Open it once before a shift.
- Anyone with the URL can control the timer. Make the app private in Streamlit's sharing
  settings if that matters.

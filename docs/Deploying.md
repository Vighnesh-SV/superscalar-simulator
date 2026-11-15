# Putting the backend online

The live demo on GitHub Pages is a static page, so it runs the JavaScript engine. To make it use the Python backend, host the backend somewhere and tell the page where it is.

## 1. Host the backend

The repository has a `Dockerfile`. Any service that runs a container works. On Render (free tier):

1. New → Web Service → connect this GitHub repository.
2. Runtime: Docker. Leave the other settings at their defaults.
3. Deploy. Note the URL it gives you, for example `https://superscalar-simulator.onrender.com`.

Opening that URL shows the simulator served by the backend. `/docs` shows the API.

To try the container locally:

```bash
docker build -t superscalar .
docker run -p 8000:8000 superscalar
```

## 2. Point the live demo at it

Either of these:

- **Per visit:** add `?api=` to the demo address, for example
  `https://vighnesh-sv.github.io/superscalar-simulator/?api=https://superscalar-simulator.onrender.com`
- **For everyone:** in `index.html`, set `const HOSTED_API='https://superscalar-simulator.onrender.com';` and merge to `main`.

The header shows **Engine: Python backend** when the connection works. If the backend is asleep or unreachable, the page falls back to the browser engine.

## Things to know

- The backend only accepts browser requests from the GitHub Pages address and local development addresses (`allow_origins` in `backend/app.py`). Add your own address there if you host the page elsewhere.
- Free hosting tiers sleep when idle. The first request after a pause can take up to a minute, and the page waits 6 seconds before falling back.
- Saved runs are stored in a SQLite file inside the container. On free tiers that file is erased on every restart, and everyone using the hosted backend shares the same list.

# Chest X-Ray Pneumonia Classifier

A small web app that classifies chest X-rays as NORMAL or PNEUMONIA. It uses a Vision Transformer (ViT) model from Hugging Face and shows a Grad-CAM heatmap of the areas that drove the prediction.

This is a learning project. It is not a medical tool.

## What it does

- Shows a gallery of chest X-rays sampled from two Hugging Face datasets.
- When you click an image, the backend runs the ViT model on it.
- The report shows the predicted label, the confidence, a Grad-CAM heatmap, and model details.
- A footer panel shows the dataset splits and class counts.

## Stack

- Backend: FastAPI, PyTorch, Hugging Face Transformers and Datasets, pytorch-grad-cam, OpenCV
- Frontend: React 18, Vite, TypeScript
- Model: `nickmuchi/vit-finetuned-chest-xray-pneumonia`
- Datasets: `hf-vision/chest-xray-pneumonia` (main) and `trpakov/chest-xray-classification` (extra gallery images)

## Run with Docker

```bash
docker-compose up --build
```

Then open http://localhost:5173. The first start downloads the model and datasets, so it can take a few minutes.

See `docs/DOCKER_DEPLOYMENT.md` and `docs/DOCKER_TROUBLESHOOTING.md` for more.

## Run locally

You need Python 3.12 and Node.js 18 or newer.

Backend:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn main:app --reload --port 8000
```

The `.env` file sets `GALLERY_CACHE_DIR=./cache/gallery`. Without it, the app tries to write to `/app/cache/gallery`, which is the Docker path.

Frontend, in a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. Vite forwards `/api` and `/static` to the backend on port 8000.

## API

| Method | Path | What it returns |
|--------|------|-----------------|
| GET | `/health` | `ok`, `degraded` (no gallery), or `loading` (503) |
| GET | `/images` | Gallery images and their labels |
| GET | `/dataset-info` | Dataset name, split counts, class counts |
| POST | `/classify` | Label, confidence, heatmap, model details |

`/classify` takes a `file` field (JPEG or PNG, up to 10 MB). Other formats get a 400.

The API docs are at http://localhost:8000/docs when the backend is running.

## Settings

The backend reads these from environment variables or `backend/.env`:

- `MODEL_ID`: Hugging Face model to load
- `DATASET_NAME`: main dataset
- `SUPPLEMENTAL_DATASET`, `SUPPLEMENTAL_DATASET_CONFIG`, `SUPPLEMENTAL_DATASET_SPLIT`: extra gallery dataset. Set `SUPPLEMENTAL_DATASET` to an empty string to turn it off.
- `GALLERY_PER_CLASS`: images per class from each dataset (default 12)
- `GALLERY_CACHE_DIR`: where gallery JPEGs are saved
- `ALLOWED_ORIGINS`: CORS origins

## Tests

```bash
cd backend
source .venv/bin/activate
python -m pytest
```

The tests mock the model and datasets, so they run offline.

## Project layout

```
backend/
  main.py              app setup and startup
  config.py            settings
  routes/              /classify, /images, /dataset-info
  services/            model, dataset gallery, Grad-CAM
  utils/image_ops.py   image checks and resizing
  tests/
frontend/src/
  api/                 API client
  components/          gallery, report, dataset panel, layout
  context/, hooks/     app state and data fetching
docs/                  Docker guides and planning notes
```

## Disclaimer

This tool is for educational purposes only and is not a substitute for professional medical diagnosis.

## License

MIT

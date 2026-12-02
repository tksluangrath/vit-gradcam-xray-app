from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    MODEL_ID: str = "nickmuchi/vit-finetuned-chest-xray-pneumonia"
    DATASET_NAME: str = "hf-vision/chest-xray-pneumonia"
    # Supplemental dataset merged into the gallery for broader visual variety
    SUPPLEMENTAL_DATASET: str = "trpakov/chest-xray-classification"
    SUPPLEMENTAL_DATASET_CONFIG: str = "full"   # name= kwarg required by this dataset
    SUPPLEMENTAL_DATASET_SPLIT: str = "valid"   # 1,165 images — fast to load
    IMG_SIZE: int = 224
    MAX_GALLERY_IMAGES: int = 48
    GALLERY_PER_CLASS: int = 12  # per class PER SOURCE; total = 4 × this value
    GALLERY_CACHE_DIR: str = "/app/cache/gallery"
    API_PORT: int = 8000
    ALLOWED_ORIGINS: list[str] = Field(
        default=["http://localhost:5173", "http://127.0.0.1:5173", "*"]
    )
    HF_DATASET_URL: str = (
        "https://huggingface.co/datasets/hf-vision/chest-xray-pneumonia"
    )
    DOWNLOAD_RETRIES: int = 3
    DOWNLOAD_RETRY_DELAY: float = 5.0
    MAX_UPLOAD_BYTES: int = 10 * 1024 * 1024  # 10 MB

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()

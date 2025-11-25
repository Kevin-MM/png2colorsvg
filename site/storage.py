import os
from abc import ABC, abstractmethod

class ImageStorage(ABC):
    @abstractmethod
    def get_image_url(self, filename):
        """Return the URL to serve the image."""
        pass

    @abstractmethod
    def get_image_path(self, filename):
        """Return the local path if available (for internal use)."""
        pass

class LocalStorage(ImageStorage):
    def __init__(self, base_dir, base_url='/images'):
        self.base_dir = base_dir
        self.base_url = base_url

    def get_image_url(self, filename):
        return f"{self.base_url}/{filename}"

    def get_image_path(self, filename):
        return os.path.join(self.base_dir, filename)

class S3Storage(ImageStorage):
    def __init__(self, bucket_name, region, access_key, secret_key):
        # Placeholder for future S3 implementation
        self.bucket = bucket_name
        self.region = region

    def get_image_url(self, filename):
        return f"https://{self.bucket}.s3.{self.region}.amazonaws.com/{filename}"

    def get_image_path(self, filename):
        raise NotImplementedError("S3 storage does not support direct file paths")

def get_storage_provider():
    """Get the storage provider configured via environment variables."""
    from dotenv import load_dotenv
    
    # Load environment variables from .env file
    env_path = os.path.join(os.path.dirname(__file__), '.env')
    load_dotenv(env_path)
    
    # Get approved images path from environment or use default
    approved_path = os.getenv('APPROVED_IMAGES_PATH')
    
    if not approved_path:
        # Default fallback: ../io/output/approved
        approved_path = os.path.abspath(
            os.path.join(os.path.dirname(__file__), '..', 'io', 'output', 'approved')
        )
    
    return LocalStorage(approved_path)


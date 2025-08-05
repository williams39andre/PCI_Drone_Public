import os
from google.cloud import storage
from typing import List


class GCSManager:
    def __init__(self, bucket_name: str):
        self.bucket_name = bucket_name
        self.client = storage.Client()
        self.bucket = self.client.bucket(bucket_name)

    def upload_frame_batch(self, local_dir: str, gcs_prefix: str = "") -> List[str]:
        """
        Uploads all files in a directory to GCS bucket with a specified prefix.

        Args:
            local_dir (str): Local directory containing files to upload.
            gcs_prefix (str): GCS prefix to prepend to the file names.

        Returns:
            List[str]: List of GCS URIs (Uniform Resource Identifier)
            for the uploaded files.
        """
        uploaded_files = []
        for filename in os.listdir(local_dir):

            if filename.startswith("."):
                # Skip hidden files (e.g., .DS_Store)
                continue

            local_path = os.path.join(local_dir, filename)

            if not filename.lower().endswith((".png", ".jpg", ".jpeg", ".gif", ".bmp")):
                # Skip non-image files
                continue

            if not os.path.isfile(os.path.join(local_dir, filename)):
                # Skip if it's not a file
                continue

            gcs_path = f"{gcs_prefix}{filename}"
            try:
                blob = self.bucket.blob(gcs_path)
                blob.upload_from_filename(local_path)
                uploaded_files.append(f"gs://{self.bucket_name}/{gcs_path}")
                print(f"Uploaded {filename} to gs://{self.bucket_name}/{gcs_path}")

            except Exception as e:
                print(f"Failed to upload {filename}: {e}")

        return uploaded_files

    # NEW!!!! NEED TO TEST!!!!
    def upload_single_file(self, local_path: str, gcs_prefix: str = "") -> str:
        """
        Uploads a single file to GCS and returns its URI.
        """
        import os

        filename = os.path.basename(local_path)
        gcs_path = os.path.join(gcs_prefix, filename)
        blob = self.bucket.blob(gcs_path)
        blob.upload_from_filename(local_path)
        gcs_uri = f"gs://{self.bucket.name}/{gcs_path}"
        print(f"Uploaded {local_path} to {gcs_uri}")
        return gcs_uri

    def list_gcs_files(self, gcs_prefix: str = "") -> List[str]:
        """
        Lists all files in the GCS bucket with a specified prefix.

        Args:
            gcs_prefix (str): GCS prefix to filter the files.

        Returns:
            List[str]: List of GCS URIs for the files.
        """
        blobs = self.client.list_blobs(self.bucket_name, prefix=gcs_prefix)
        return [
            f"gs://{self.bucket_name}/{blob.name}"
            for blob in blobs
            if not blob.name.endswith("/")
        ]

"""
single_image_upload.py

This script processes a single image through the PCI pipeline:
- Inserts metadata into the database
- Uploads the image to GCS
- Runs PCI scoring with Vertex AI
- Updates the database with the PCI result
"""

from src.metadata_builder import MetadataBuilder
from src.pci_result import pci_result
from src.database_manager import DatabaseManager
from src.gcs_manager import GCSManager
from src.vertex_ai_manager import VertexAIManager
from src.configuration import settings
import os
import vertexai
import argparse


# NEW!! NEED TO TEST AND COMMENT!!!!!!
def parse_arguments():
    """Parse and return command line arguments for the single image processing pipeline."""
    parser = argparse.ArgumentParser(
        description="PCI Drone Single Image Processing Pipeline"
    )
    parser.add_argument("image_path", type=str, help="Path to input image file")
    parser.add_argument(
        "--bucket-name",
        type=str,
        default="pci-drone-frames",
        help="GCS bucket name (default: pci-drone-frames)",
    )
    parser.add_argument(
        "--gcs-prefix",
        type=str,
        default="extracted_frames/",
        help="GCS prefix for uploaded files (default: extracted_frames/)",
    )
    parser.add_argument(
        "--output-csv",
        type=str,
        default="single_image_pci_export.csv",
        help="Output CSV filename (default: single_image_pci_export.csv)",
    )
    parser.add_argument(
        "--location", type=str, default="", help="Location metadata for the image"
    )
    parser.add_argument(
        "--latitude", type=float, default=None, help="Latitude coordinate for the image"
    )
    parser.add_argument(
        "--longitude",
        type=float,
        default=None,
        help="Longitude coordinate for the image",
    )
    return parser.parse_args()


def main(
    image_path: str,
    bucket_name: str = "pci-drone-frames",
    gcs_prefix: str = "extracted_frames/",
    output_csv: str = "single_image_pci_export.csv",
    location: str = "",
    latitude: float = None,
    longitude: float = None,
):
    """
    Main entry point for processing a single image through the entire PCI pipeline.

    Args:
        imagepath (str): Path to the input image file.
        bucket_name (str): Name of the GCS bucket to upload the image.
        gcs_prefix (str): Prefix for the GCS path where the image will be stored.
        output_csv (str): Name of the output CSV file to export results.
        location (str): Location metadata for the image.
        latitude (float): Latitude coordinate for the image.
        longitude (float): Longitude coordinate for the image.

    Returns:
        bool: True if the pipeline completed successfully, False if there was an error.
    Steps:
    1. Prepare metadata for the single image and insert it into the database.
    2. Upload the single image to Google Cloud Storage (GCS).
    3. Run Vertex AI to get the PCI score for the image.
    4. Update the database with the PCI result.
    5. Export the updated database to a CSV file.
    """

    # Validate image file exists
    if not os.path.exists(image_path):
        print(f"Error: The image file '{image_path}' does not exist.")
        return False

    print(f"Processing image: {image_path}")
    print(f"Using GCS bucket: {bucket_name}")
    print(f"Outfile CSV: {output_csv}")

    try:
        # --- Step 1: Prepare metadata and insert into DB ---
        metadata = MetadataBuilder.build_metadata(
            filepath=image_path,
            frame_count=0,
            location=location,
            latitude=latitude,
            longitude=longitude,
            pci_score=None,
            notes="",
        )
        empty_pci_result = pci_result(
            score=None, distresses=[], notes="", raw_text="{}"
        )
        db_manager = DatabaseManager()
        db_manager.insert_frame_metadata(metadata, empty_pci_result)

        # --- Step 2: Upload the single image to GCS ---
        gcs_manager = GCSManager(bucket_name=bucket_name)
        gcs_uri = gcs_manager.upload_single_file(image_path, gcs_prefix=gcs_prefix)

        # --- Step 3: Run Vertex AI on the single image ---
        vertexai.init(project=settings.GCP_PROJECT_ID, location=settings.GCP_LOCATION)
        vertex_manager = VertexAIManager()
        vertex_response_single = vertex_manager.get_pci_score(gcs_uri)

        # --- Step 4: Update the DB with the PCI result ---
        if vertex_response_single:
            # Update the row for this image with the PCI result
            db_manager.store_pci_data({gcs_uri: vertex_response_single})
            print(f"PCIResult for {gcs_uri}: {vertex_response_single}")
        else:
            print("No PCI result returned.")

        # --- Step 5: Export the updated database to CSV ---
        db_manager.export_to_csv(output_csv)

        db_manager.close_db_connection()
        print(f"Pipeline completed successfully. Results exported to {output_csv}")
        return True

    except Exception as e:
        print(f"Pipeline failed with error: {e}")
        return False


# --- Main ---
if __name__ == "__main__":
    try:
        args = parse_arguments()
        success = main(
            image_path=args.image_path,
            bucket_name=args.bucket_name,
            gcs_prefix=args.gcs_prefix,
            output_csv=args.output_csv,
            location=args.location,
            latitude=args.latitude,
            longitude=args.longitude,
        )
        if success is False:
            exit(1)
    except SystemExit as e:
        if e.code == 2:
            print("\nError: Missing required arguments.")
            print("Usage: python single_image_pipeline.py <image_path> [options]")
            print("Example: python single_image_pipeline.py /path/to/image.jpg")
            print("\nFor help: python single_image_pipeline.py --help")
        exit(e.code)

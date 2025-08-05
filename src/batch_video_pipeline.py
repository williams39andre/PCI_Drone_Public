"""
main.py

Main pipeline script for the PCI Drone Project.

This script performs a full batch processing workflow on a drone video file by:
- Extracting image frames from the video at specified intervals
- Inserting frame metadata into a SQLite database
- Uploading frames to Google Cloud Storage (GCS)
- Running PCI scoring using Vertex AI Gemini Vision
- Storing model responses and PCI scores in the database
- Exporting the final annotated data to a CSV file for reporting

Intended for offline analysis and condition monitoring of pavement via drone footage.
"""

import os
import vertexai
import argparse
from dotenv import load_dotenv

from src.frame_extraction import FrameExtractor
from src.database_manager import DatabaseManager
from src.gcs_manager import GCSManager
from src.vertex_ai_manager import VertexAIManager
from src.prompt import prompt_detailed
from src.configuration import settings
from pdf_tools.pdf_report_generator import PCIReportGenerator

# Load environment variables from the .env file
load_dotenv()


def parse_arguments():
    """
    Parse and return command line arguments for the PCI Drone video processing pipeline.

    Returns:
           argparse.Namespace: Parsed command line arguments containing:
               - video_file (str): Path to the input video file (positional argument).
               - output_dir (str): Directory to store extracted frames (default: "frames").
               - frame_interval (int): Frame sampling interval (every N frames, default: 30).
               - csv_filename (str): CSV output filename (default: "pci_export.csv").
               - generate_pdf (bool): Whether to generate PDF report (default: False).
               - pdf_output (str): PDF output filename (default: "pci_analysis_report.pdf").
    """
    parser = argparse.ArgumentParser(description="PCI Drone Video Processing Pipeline")
    parser.add_argument("video_file", type=str, help="Path to input video file")
    parser.add_argument(
        "--output_dir",
        type=str,
        default="frames",
        help="Directory to store extracted frames",
    )
    parser.add_argument(
        "--frame_interval",
        type=int,
        default=30,
        help="Frame sampling interval (every N frames)",
    )
    parser.add_argument(
        "--csv_filename",
        type=str,
        default="pci_export.csv",
        help="CSV output filename (default: pci_export.csv)",
    )
    parser.add_argument(
        "--generate-pdf",
        action="store_true",
        default=True,
        help="Generate PDF report after processing",
    )
    parser.add_argument(
        "--pdf-output",
        type=str,
        default="pci_analysis_report.pdf",
        help="PDF output filename (default: pci_analysis_report.pdf)",
    )
    return parser.parse_args()


def main():
    """
    Main entry point for the PCI Drone batch processing pipeline.

    This function runs the entire video analysis pipeline in the following steps:
    1. Extract frames from a drone video at fixed intervals.
    2. Save frames locally and insert metadata into the SQLite database.
    3. Upload the extracted frames to Google Cloud Storage (GCS).
    4. Use Vertex AI's Gemini Vision model to evaluate pavement condition and assign PCI scores.
    5. Update the database with the model's responses and PCI scores.
    6. Export the full dataset to a CSV file for external use.
    7. Generate PDF report (if requested).
    8. Print the results and gracefully close the database connection.
    """

    args = parse_arguments()
    # --- Configurations ---
    video_file = args.video_file  # Path to input video
    output_dir = args.output_dir  # Directory to store extracted frames
    frame_interval = args.frame_interval  # Frame sampling interval (every N frames)
    csv_filename = args.csv_filename  # Output CSV filename

    # --- STEP 1: Extract frames from video ---
    frame_selector = FrameExtractor(video_file, output_dir, frame_interval)
    frame_selector.extract()

    # --- STEP 2: Upload frames to GCS ---
    gcs_manager = GCSManager(bucket_name="pci-drone-frames")
    gcs_uris = gcs_manager.upload_frame_batch(
        output_dir, gcs_prefix="extracted_frames/"
    )

    # --- STEP 3: PCI scoring with Vertex AI ---
    vertexai.init(project=settings.GCP_PROJECT_ID, location=settings.GCP_LOCATION)
    vertex_manager = VertexAIManager()
    vertex_response = vertex_manager.get_pci_scores_batch(gcs_uris)

    # --- STEP 4: Store PCI results in the database ---
    db_manager = DatabaseManager()
    db_manager.store_pci_data(vertex_response)

    # --- STEP 5: Export annotated results to CSV ---
    db_manager.export_to_csv(csv_filename)

    # --- STEP 6: Generate PDF Report (if requested) ---
    if args.generate_pdf:
        print("\n📄 Generating PDF report...")
        try:
            # Check if CSV exists in current location, if not try data/csv_files/
            if not os.path.exists(csv_filename):
                csv_path = f"data/csv_files/{csv_filename}"
                if os.path.exists(csv_path):
                    print(f"Using CSV from: {csv_path}")
                    csv_filename = csv_path

            pdf_generator = PCIReportGenerator(
                csv_filename, args.pdf_output, output_dir
            )
            report_path = pdf_generator.generate_report()
            print(f"✅ PDF report generated: {report_path}")
        except Exception as e:
            print(f"⚠️  Could not generate PDF report: {e}")
            import traceback

            traceback.print_exc()

    # --- STEP 7: Print results and close database ---
    for uri, score in vertex_response.items():
        print(f"Frame: {uri}, PCI Score: {score}")

    # --- STEP 8: Gracefully close the database connection ---
    db_manager.close_db_connection()


# --- Main ---
if __name__ == "__main__":
    main()

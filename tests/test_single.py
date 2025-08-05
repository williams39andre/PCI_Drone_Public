from src.vertex_ai_manager import VertexAIManager
from src.gcs_manager import GCSManager
import sys
import os


def test_single_image(gcs_uri: str):
    manager = VertexAIManager()
    result = manager.get_pci_score(gcs_uri)
    print(f"PCIResult for {gcs_uri}:")
    print(result)


if __name__ == "__main__":
    # Check if a local file path was provided as argument
    if len(sys.argv) > 1:
        local_file_path = sys.argv[1]
        if os.path.exists(local_file_path):
            # Upload the file to GCS first
            gcs_manager = GCSManager("pci-drone-frames")
            gcs_uri = gcs_manager.upload_single_file(local_file_path, gcs_prefix="extracted_frames/")
            test_single_image(gcs_uri)
        else:
            print(f"Error: File {local_file_path} does not exist.")
    else:
        # Fallback to hardcoded URI for backward compatibility
        test_uri = "gs://pci-drone-frames/extracted_frames/high_raveling_55_69.png"
        test_single_image(test_uri)

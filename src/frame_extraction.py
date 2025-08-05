import cv2
import os
import numpy as np
from datetime import datetime
from src.utils import create_output_folder
from src.database_manager import DatabaseManager
from src.metadata_builder import MetadataBuilder
from src.pci_result import pci_result


class FrameExtractor:
    """
    Handles the extraction of frames froma video files and stores metadata
    about each frame in a PostgreSQL database using the DatabaseManager class.

    Attributes:
        video_path (str): Path to the input video file.
        output_folder (str): Directory where extracted frames will be saved.
        frame_interval (int): Interval (in frames) between extractions.
        db_manager (DatabaseManager): Instance of DatabaseManager to handle metadata storage.
    """

    # Self refers to the instance of the class that is being created.
    # It's used to access variables and methods associated with the class instance.

    def __init__(self, video_path: str, output_folder: str, frame_interval: int):
        """
        Initializes the FrameExtractor with video path, output directory,
        and frame extraction interval.

        Args:
            video_path (str): Path to the input video file.
            output_folder (str): Directory where extracted frames will be saved.
            frame_interval (int): Interval (in frames) between extractions
        """
        self.video_path = video_path
        self.output_folder = output_folder
        self.frame_interval = frame_interval
        self.db_manager = DatabaseManager()  # Create an instance of DatabaseManager
        create_output_folder(output_folder)

    # Future code will extract frames based on
    # scence changes, quality, distresses, distance, etc
    # but for now, it will extract every nth frame

    def extract(self) -> None:
        """
        Extracts every nth frame (based on frame_interval) from the video,
        saves it to the output folder, and stores metadata in the database.

        Future improvements:
            - Implement smarter frame selection based on scene changes, quality,
              GPS data, detected distresses, distance, etc.
            - Add error handling for video processing.

        Raises:
            ValueError: If the video file cannot be opened.
        """

        cap = cv2.VideoCapture(self.video_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video file: {self.video_path}")

        frame_count = 0
        saved_count = 0

        while True:
            # Read the next frame from the video.
            ret, frame = cap.read()
            if not ret:
                break  # Exit loop if no frame is read

            # Save the frame only if it's at the specified interval (Every nth frame)
            # Ex: frame_interval = 30 , so every 30th frame gets saved
            if frame_count % self.frame_interval == 0:
                filepath = self.save_frame(frame, frame_count)
                # Required arguments are those w/out default values
                metadata = MetadataBuilder.build_metadata(filepath, frame_count)
                if self.db_manager:
                    # Create a placeholder pci_result (adjust as needed)
                    # currently we are not processing the PCI score
                    # but we will save an empty pci_result object
                    # to the database for each frame
                    empty_pci_result = pci_result(
                        score=None, distresses=[], notes="", raw_text=""
                    )
                    self.db_manager.insert_frame_metadata(metadata, empty_pci_result)
                else:
                    print("Database manager not initialized. Skipping metadata save.")
                saved_count += 1

            frame_count += 1

        cap.release()
        print(f"Done. Saved {saved_count} frames to '{self.output_folder}'.")

    def save_frame(self, frame: np.ndarray, count: int) -> str:
        """
        Saves a single video frame to the output folder.

        Args:
            frame (numpy.ndarray): The image frame to save.
            count (int): The current frame number for naming the file.

        Returns:
            str: The full path to the saved image file.
        """
        filename = os.path.join(self.output_folder, f"frame_{count}.jpg")
        cv2.imwrite(filename, frame)
        print(f"Saved: {filename}")
        return filename


if __name__ == "__main__":
    # Example usage
    video_file = "video_upload/droneVideo.mp4"  # Path to the video file
    output_dir = "frames"  # Directory to save extracted frames
    frame_interval = 30  # Extract every 30th frame

    extractor = FrameExtractor(video_file, output_dir, frame_interval)
    extractor.extract()

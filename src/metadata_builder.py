import os
from datetime import datetime


class MetadataBuilder:
    """
    Utility class for generating metadata dictionaries for video frames.

    This class is implemented as a static utility because it does not require
    any internal state or instance-specific data. All metadata is genrated purely
    from the provided parameters, making it suitable for static methods.
    """

    @staticmethod
    def build_metadata(
        filepath: str,
        frame_count: int,
        location: str = "",
        latitude: float = None,
        longitude: float = None,
        pci_score: float = 0.0,
        notes: str = "",
    ) -> dict:
        """
        Builds a metadata dictionary for a video frame.

        Args:
            filepath (str): Full path to the saved frame image.
            frame_count (int): The frame number or count in the video.
            location (str, optional): Descriptive location of the frame. Defaults to "".
            latitude (float, optional): GPS Latitude coordinate. Defaults to None.
            longitude (float, optional): GPS Longitude coordinate. Defaults to None.
            notes (str, optional): Additional notes about the frame. Defaults to "".

        Todo:
            - Use GIS data for automatic integration to clients existing
              Pavement Management System (PMS) or GIS software if available.

        Returns:
            dict: A dictionary containing metadata for the video frame.
        """
        filename = os.path.basename(filepath)
        metadata = {
            "filename": filename,
            "filepath": filepath,
            "location": location,
            "latitude": latitude,
            "longitude": longitude,
            "date_taken": datetime.now(),  # or get from EXIF if image has one
            "device_info": "Example Device Info",  # Can replace this later
            "pci_score": pci_score,  # Placeholder for PCI score, can be updated later
            "notes": notes,
        }
        return metadata

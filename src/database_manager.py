import psycopg2
import pandas as pd
import os
from typing import Dict
from src.configuration import settings
from psycopg2 import sql
from src.vertex_ai_manager import VertexAIManager
from src.pci_result import pci_result

# from src.frame_extraction import FrameExtractor


# DatabaseManager class to handle database operations.


class DatabaseManager:
    """
    Handles all PostgreSQL database operations for image metadata.

    Attributes:
        conn (psycopg2.connection): Active connection to PostgreSQL database.
    """

    # Initializes the DatabaseManager and connects to the PostgreSQL database.
    def __init__(self):
        """
        Initializes the DatabaseManager, connects to the database
        """
        self.conn = None
        self.connect()
        # Table creation inside of constructor, ensuring the table
        # is automatically created, if it donesn't exist,
        # every time an instance of DatabaseManager is created.
        self.create_table()  # Create the table if it doesn't exist

    def connect(self) -> None:
        """
        Establish a connection to the PostgreSQL database using
        configuration values from settings module.
        """

        try:
            self.conn = psycopg2.connect(
                dbname=settings.DB_NAME,
                user=settings.DB_USER,
                password=settings.DB_PASSWORD,
                host=settings.DB_HOST,
                port=settings.DB_PORT,
            )
            print("Database connection established successfully.")
        except psycopg2.Error as e:
            print("Unable to connect:", e)

    # Create a table to store raw image metadata.
    def create_table(self) -> None:
        """
        Creates the 'raw_images' table in the databse if it does not already exist.
        model_response so that it can easily query or extract any field from the JSONB object.
        """
        try:
            with self.conn.cursor() as cur:
                cur.execute(
                    """CREATE TABLE IF NOT EXISTS raw_images(
                            id SERIAL PRIMARY KEY,
                            filename VARCHAR(255) NOT NULL UNIQUE,
                            filepath TEXT,
                            location TEXT,
                            latitude DOUBLE PRECISION,
                            longitude DOUBLE PRECISION,
                            date_taken TIMESTAMP,
                            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            device_info TEXT, 
                            pci_score DOUBLE PRECISION,
                            model_response JSONB,
                            distresses TEXT[],
                            notes TEXT
                                    
                );
                """
                )
                self.conn.commit()
        except psycopg2.Error as e:
            print("Error creating table:", e)

    def insert_frame_metadata(self, metadata: dict, pci_result: pci_result) -> None:
        """
        Inserts metadata for a single frame into the 'raw_images' table.
        Args:
            metadata (dict): Frame metadata containing:
            - filename (str): Name of the image file.
            - filepath (str): Full path to the image file.
            - location (str): Location where the image was taken.
            - latitude (float): Latitude of the image location.
            - longitude (float): Longitude of the image location.
            - date_taken (datetime): Date and time when the image was taken.
            - device_info (str): Information about the device used to take the image.
            - pci_score (float): PCI score of the image from Google Vertex AI.
            - notes (str): Any additional notes about the image.
        """
        try:
            with self.conn.cursor() as cur:
                # At the end of VALUES is where we add a ON CONFLICT clause
                # to avoid inserting duplicate entries
                insert_query = """
                    INSERT INTO raw_images (filename, filepath, location,
                    latitude, longitude, date_taken, device_info, pci_score, distresses, notes)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (filename) DO NOTHING; 
                """
                cur.execute(
                    insert_query,
                    (
                        metadata["filename"],
                        metadata["filepath"],
                        metadata["location"],
                        metadata["latitude"],
                        metadata["longitude"],
                        metadata["date_taken"],
                        metadata["device_info"],
                        pci_result.score,
                        pci_result.distresses,
                        pci_result.notes,
                    ),
                )

                self.conn.commit()  # Commit the transaction

                if cur.rowcount == 0:
                    print(
                        f"Metadata for {metadata['filename']} already exists. Skipping insert."
                    )
                else:
                    # If rowcount is not 0, it means a new row was inserted
                    # and we can print a success message
                    print(f"Inserted metadata for {metadata['filename']}")
        except psycopg2.Error as e:
            print("Error inserting metadata:", e)
            self.conn.rollback()  # Rollback on error to maintain integrity

    def fetch_frame_data(self) -> pd.DataFrame:
        """
        Fetches all rows from the 'raw_images' table.

        Returns:
            pd.DataFrame: DataFrame containing all image metadata records
        """
        try:
            with self.conn.cursor() as cur:
                cur.execute("SELECT * FROM raw_images")
                # Fetches all results of query and store as a list of tuples
                # A tuple is an entire row from the table
                rows = cur.fetchall()

                # Creates a list called columns that contains the names
                # of all the columns returned by the query
                columns = [desc[0] for desc in cur.description]

                # Returns a pandas DataFrame with the rows and columns
                return pd.DataFrame(rows, columns=columns)
        except psycopg2.Error as e:
            print("Error fetching frame data:", e)
            return pd.DataFrame()  # Return an empty DataFrame on error

    def store_pci_data(self, pci_results: Dict[str, pci_result]) -> None:
        """
        Stores PCI data in the 'raw_images' table.

        Args:
            pci_results (Dict[str, pci_result]): Mapping of GCS URI to pci_result object.
        """
        try:
            with self.conn.cursor() as cur:
                for uri, result in pci_results.items():
                    filename = uri.split("/")[-1]
                    print(
                        "Updating:",
                        filename,
                        result.score,
                        result.raw_text,
                        result.distresses,
                        result.notes,
                    )  # For debugging purposes
                    cur.execute(
                        """
                        UPDATE raw_images
                        SET pci_score = %s,
                            model_response = %s,
                            distresses = %s,
                            notes = %s
                        WHERE filename = %s
                        """,
                        (
                            result.score,
                            result.raw_text,  # Assuming raw_text is part of pci_result
                            result.distresses,
                            result.notes,
                            filename,
                        ),
                    )
            self.conn.commit()  # Commit the transaction
            print("PCI data updated successfully.")

        except Exception as e:  # Catch all exceptions to handle errors
            print("Error storing PCI data:", e)
            self.conn.rollback()

    def export_to_csv(self, filename: str, directory: str = "data/csv_files") -> None:
        """
        Exports the 'raw_images' table to a CSV file.

        Args:
            filename (str): Name of the output CSV file (e.g., 'pci_export.csv').
            directory (str, optional): Directory to save the file in. Defaults to 'data/csv_files'.

        Behavior:
            - If the specified directory does not exist, it will be created.
            - Saves the CSV to <directory>/<filename>
        """
        try:
            os.makedirs(directory, exist_ok=True)
            full_path = os.path.join(directory, filename)

            df = self.fetch_frame_data()
            if not df.empty:
                df.to_csv(full_path, index=False)
                print(f"Data exported to {full_path} successfully.")
            else:
                print("No data to export. DataFrame is empty.")
        except Exception as e:
            print(f"Error exporting data to CSV: {e}")

    def close_db_connection(self) -> None:
        """
        Commits any pending changes and closes the database connection.
        """
        try:
            if self.conn:
                self.conn.commit()
                self.conn.close()
                print("Database connection closed.")
        except psycopg2.Error as e:
            print("Error closing database connection:", e)

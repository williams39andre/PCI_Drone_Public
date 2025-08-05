import re
import json
from typing import List, Dict, Optional
from vertexai.generative_models import GenerativeModel, Part
from src.configuration import settings
from google.api_core.exceptions import NotFound, Forbidden, GoogleAPIError
from src.gcs_manager import GCSManager
from src.pci_result import pci_result
from src.prompt import get_active_prompt


class VertexAIManager:
    """
    Manages interaction with Google Vertex AI to generate PCI scores using Gemini Vision.
    Provides methods to send images and prompts to the model and retrieve PCI scores.
    """

    DISTRESS_TYPES = [
        "crack sealing deficiency",
        "alligator cracking",
        "pathing",
        "debonding",
        "block and transverse cracking",
        "wheel track cracking",
        "longitudinal cracking",
        "edge cracking",
        "thermal cracking",
        "potholes",
        "rutting",
        "settlement",
        "bleeding",
        "debonding",
    ]

    def __init__(self, model_name: str = settings.GEMINI_MODEL_NAME):
        """
        Initialize the Gemini Vision model from Vertex AI.

        Args:
            model_name (str): Gemini Vision model name, e.g., "gemini-1.5-flash".
        """
        self.model = GenerativeModel(model_name)

    def get_pci_score(self, gcs_uri: str) -> Optional[pci_result]:
        """
        Sends a prompt and image from GCS to Gemini and extracts a PCI score.

        Args:
            gcs_uri (str): Google Cloud Storage URI of the input image.
            prompt (str): Instructional prompt guiding the model to output a PCI score.

        Returns:
            Optional[float]: The extracted PCI score as a float, or None if extraction fails.

        Todo:
            - Reconfigure the prompt to fit the new object type.
            - Reconfigure the database to accept and store the PCIResult object.
            - Handle the differnt cases for handling the pci score and distresses.
            - Add error handling for GCS access issues.
            - Add error handling for model response parsing.
            - Add logging for debugging and monitoring.
        """
        try:
            # Step 1: Load the image from GCS into a Part object
            image_part = Part.from_uri(uri=gcs_uri, mime_type="image/jpeg")
        except NotFound:
            print(f"GCS NotFound: Bucket or object not found for URI: {gcs_uri}")
            return None
        except Forbidden:
            print(f"GCS Forbidden: Access denied for URI: {gcs_uri}")
            return None
        except GoogleAPIError as e:
            print(f"GCS API Error: {e} for URI: {gcs_uri}")
            return None
        except Exception as e:
            print(f"Unexpected GCS error: {e} for URI: {gcs_uri}")
            return None

        try:

            active_prompt = (
                get_active_prompt()
            )  # Get the active prompt based on configuration
            response = self.model.generate_content([active_prompt, image_part])
            raw_response = getattr(response, "text", str(response))

            # Strip markdown code fences if present (handles ```json and ```)
            lines = raw_response.split("\n")
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            raw_response = "\n".join(lines).strip()

            print(f"Raw model response for {gcs_uri}: {raw_response}")

            try:
                parsed = json.loads(raw_response)
                pci_score = parsed.get("score")
                distresses_found = parsed.get("distresses", [])
                notes = parsed.get("notes", "")
                return pci_result(
                    score=pci_score,
                    raw_text=raw_response,
                    distresses=distresses_found,
                    notes=notes,
                )
            except json.JSONDecodeError:
                # JSON parsing failed, fall back to regex extraction
                pass

            try:
                pci_score = float(raw_response)
            except ValueError:
                # Fallback - extract all numeric values and compute the average
                numbers = re.findall(r"\d{1,3}(?:\.\d+)?", raw_response)
                if numbers:
                    pci_score = sum(float(num) for num in numbers) / len(numbers)
                else:
                    pci_score = None
            # Find all distress types in the response
            distresses_found = [
                distress
                for distress in self.DISTRESS_TYPES
                if distress in raw_response.lower()
            ]

            if pci_score is None:
                # Step 6: If no score found, return None
                print(f"No PCI score found in response: '{raw_response}'")
                return None

            return pci_result(
                score=pci_score,
                distresses=distresses_found,
                notes="Notes not available - JSON parsing failed",  # No parsed notes available in this case,
                raw_text=raw_response,
            )

        except Exception as e:
            print(f"Error getting PCI score from {gcs_uri}: {e}")
            return None

    def get_pci_scores_batch(self, gcs_uris: List[str]) -> Dict[str, pci_result]:
        """
        Processes a batch of images through Gemini Vision to get PCI scores.

        Args:
            gcs_uris (List[str]): List of GCS URIs of images.

        Returns:
            Dict[str, pci_result]: Mapping of image URI to PCI result.
        """
        scores = {}

        # Step 1: Iterate through each image URI
        for uri in gcs_uris:
            # Step 2: Get PCI score for current image and store in the dictionary
            score = self.get_pci_score(uri)

            # Step 3: Store the result in the dictionary
            scores[uri] = score

        # Step 4: Return the full dictionary of scores
        return scores


if __name__ == "__main__":
    gcs_manager = GCSManager("pci-drone-frames")
    gcs_uris = gcs_manager.list_gcs_files(gcs_prefix="extracted_frames/")

    manager = VertexAIManager()
    scores = manager.get_pci_scores_batch(gcs_uris)

    print("\n--- PCI Scores ---")
    for uri, score in scores.items():
        print(f"Frame: {uri}, PCI Score: {score}")

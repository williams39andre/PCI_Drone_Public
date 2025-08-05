from dataclasses import dataclass
from typing import List, Optional


@dataclass
class pci_result:
    """
    Dataclass representing the result of a PCI score evaluation.

    Attributes:
        score (Optional[float]): The PCI score extracted from the model's response, or None if not found.
        distresses (List[str]): List of distress types identified in the image.
        raw_text (str): The raw text response from the model, which may contain additional information
                         or context about the PCI evaluation.
    """

    score: Optional[float]
    distresses: List[str]
    notes: Optional[str]
    raw_text: str = "{}"  # Default to empty JSON string if no raw text is provided

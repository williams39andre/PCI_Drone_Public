import unittest
from unittest.mock import patch, MagicMock
from src.vertex_ai_manager import VertexAIManager
from src.pci_result import pci_result
from google.api_core.exceptions import GoogleAPIError, NotFound, Forbidden


class TestVertexAIManager(unittest.TestCase):
    """
    Unit test case for VertexAIManager class methods.
    Tests cover single and batch PCI scoring, error handling, and edge cases.
    """

    def setUp(self):
        """
        Set up the test fixture before each test method.
        Instantiates a VertexAIManager with a test model name.
        """
        self.manager = VertexAIManager(model_name="gemini-1.0-pro-vision")

    def test_get_pci_score(self):
        """
        Test get_pci_score() method of VertexAIManager using a mocked Gemini Vision model response.

        This test verifies that:
            - The method correctly processes a GCS URI.
            - The mocked model's generate_content method returns a fixed response.
            - The PCI score is parsed from the response and returned as a pci_result.
        Steps:
            1. Set up a fake GCS URI.
            2. Mock the response from the Gemini Vision model to return a fixed string.
            3. Patch the model's generate_content method to return the mocked response.
            4. Patch Part.from_uri to mock image loading.
            5. Call get_pci_score with the fake GCS URI.
            6. Assert that the returned result is a pci_result and matches the expected values.
        """
        fake_gcs_uri = "gs://bucket/image.jpg"
        fake_response = MagicMock()
        fake_response.text = '{"score": 85.5, "distresses": ["alligator cracking"], "notes": "moderate severity"}'

        # Patch the model's generate_content and Part.from_uri for mocking
        with patch.object(
            self.manager.model, "generate_content", return_value=fake_response
        ):
            with patch("src.vertex_ai_manager.Part.from_uri") as mock_part:
                mock_part.return_value = MagicMock()  # Mock image part
                with patch("src.vertex_ai_manager.get_active_prompt") as mock_prompt:
                    mock_prompt.return_value = "Calculate the PCI score for this image."
                    result = self.manager.get_pci_score(fake_gcs_uri)
            # Assert the result is as expected
            self.assertIsInstance(result, pci_result)
            self.assertAlmostEqual(
                result.score, 85.5
            )  # AlmostEqual to handle float precision
            self.assertTrue(
                any("alligator" in distress.lower() for distress in result.distresses)
            )
            self.assertIn("moderate", result.notes.lower())

    def test_get_pci_scores_batch(self):
        """
        Test get_pci_scores_batch() method for batch PCI scoring.
        Verifies that the batch method calls get_pci_score for each URI and returns correct results.
        """
        fake_gcs_uris = ["gs://bucket/image1.jpg", "gs://bucket/image2.jpg"]
        fake_response = {
            "gs://bucket/image1.jpg": pci_result(
                score=85.5,
                distresses=["alligator cracking"],
                notes="moderate severity",
                raw_text="The PCI score is 85.5. Distresses: alligator cracking. Notes: moderate severity.",
            ),
            "gs://bucket/image2.jpg": pci_result(
                score=90.0, distresses=[], notes="", raw_text="The PCI score is 90.0."
            ),
        }

        def mock_get_pci_score(gcs_uri):
            # Print for debugging which URIs are called
            print(f"MOCK CALLED: {gcs_uri}")
            return fake_response[gcs_uri]

        # Patch the instance method get_pci_score
        with patch.object(
            self.manager, "get_pci_score", side_effect=mock_get_pci_score
        ) as mock_method:
            scores = self.manager.get_pci_scores_batch(fake_gcs_uris)

            # Assert the batch results are as expected
            self.assertEqual(scores, fake_response)
            self.assertIsInstance(scores, dict)
            self.assertIn("gs://bucket/image1.jpg", scores)
            self.assertIn("gs://bucket/image2.jpg", scores)
            self.assertEqual(scores["gs://bucket/image1.jpg"].score, 85.5)
            self.assertEqual(scores["gs://bucket/image2.jpg"].score, 90.0)
            self.assertEqual(mock_method.call_count, 2)
            mock_method.assert_any_call("gs://bucket/image1.jpg")
            mock_method.assert_any_call("gs://bucket/image2.jpg")

    def test_get_pci_score_bad_gcs_uri(self):
        """
        Test get_pci_score() with an unexpected GCS error (generic Exception).
        Verifies that the method returns None when an unknown error occurs.
        """
        bad_gcs_uri = "gs://bucket/invalid_image.jpg"

        # Patch Part.from_uri to raise a generic Exception
        with patch(
            "src.vertex_ai_manager.Part.from_uri", side_effect=Exception("GCS error")
        ):
            result = self.manager.get_pci_score(bad_gcs_uri)
            self.assertIsNone(result)

    @patch("src.vertex_ai_manager.Part.from_uri", side_effect=NotFound("Not found"))
    def test_get_pci_score_not_found(self, mock_part):
        """
        Test get_pci_score() with a NotFound error.
        Verifies that the method returns None when the image is missing.
        """
        result = self.manager.get_pci_score("gs://bucket/missing.jpg")
        self.assertIsNone(result)

    @patch(
        "src.vertex_ai_manager.Part.from_uri", side_effect=Forbidden("Access denied")
    )
    def test_get_pci_score_forbidden(self, mock_part):
        """
        Test get_pci_score() with a Forbidden error.
        Verifies that the method returns None when access is denied.
        """
        result = self.manager.get_pci_score("gs://bucket/forbidden.jpg")
        self.assertIsNone(result)

    @patch(
        "src.vertex_ai_manager.Part.from_uri",
        side_effect=GoogleAPIError("GCS API error"),
    )
    def test_get_pci_score_google_api_error(self, mock_part):
        """
        Test get_pci_score() with a GoogleAPIError.
        Verifies that the method returns None when a generic API error occurs.
        """
        result = self.manager.get_pci_score("gs://bucket/api_error.jpg")
        self.assertIsNone(result)

    def test_get_pci_score_no_number(self):
        """
        Test get_pci_score() when the model returns a response with no numbers.
        Verifies that the method returns None when no PCI score can be extracted.
        """
        fake_gcs_uri = "gs://bucket/image.jpg"

        fake_response = MagicMock()
        fake_response.text = "Unable to determine PCI."

        manager = VertexAIManager(model_name="gemini-1.0-pro-vision")

        # Patch generate_content to return a response with no numbers
        with patch.object(
            manager.model, "generate_content", return_value=fake_response
        ):
            with patch("src.vertex_ai_manager.Part.from_uri") as mock_part:
                mock_part.return_value = (
                    MagicMock()
                )  # Simulate successful image loading
                with patch("src.vertex_ai_manager.get_active_prompt") as mock_prompt:
                    mock_prompt.return_value = "Calculate the PCI score for this image."
                    result = manager.get_pci_score(fake_gcs_uri)
                    self.assertIsNone(result)


if __name__ == "__main__":
    # Run all unittests in this file if executed as a script
    unittest.main()

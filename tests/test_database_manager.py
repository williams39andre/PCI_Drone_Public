import unittest
from unittest.mock import patch, MagicMock
from src.database_manager import DatabaseManager


class TestDatabaseManager(unittest.TestCase):
    """
    Unit tests for the DatabaseManager class, focusing on the store_pci_data method.
    """

    def setUp(self):
        """
        Test setup:
            - Patch DatabaseManager.connect and create_table to prevent real DB calls.
            - Create a DatabaseManager instance.
            - Substitute the real connection with a MagicMock.
            - Setup references to the mock connection and cursor.
        """
        patcher_connect = patch.object(DatabaseManager, "connect")
        patcher_create_table = patch.object(DatabaseManager, "create_table")
        self.addCleanup(patcher_connect.stop)
        self.addCleanup(patcher_create_table.stop)
        patcher_connect.start()
        patcher_create_table.start()

        self.mock_conn = MagicMock()
        self.mock_cursor = self.mock_conn.cursor.return_value.__enter__.return_value

        self.db_manager = DatabaseManager()
        self.db_manager.conn = self.mock_conn

    def test_store_pci_data_success(self):
        """
        Test that store_pci_data:
            - Calls execute with correct SQL and parameters for each PCI score.
            - Commits the transaction on success.
            - Does not call rollback on success.
        Steps:
            1. Prepare a fake PCI scores dictionary.
            2. Patch print to suppress output.
            3. Call store_pci_data.
            4. Assert that cursor.execute is called with correct parameters for each file.
            5. Assert that commit is called once.
            6. Assert that rollback is not called.
        """
        # Step 1: Prepare input
        # Define a simple pci_result namedtuple for testing
        from collections import namedtuple

        pci_result = namedtuple(
            "pci_result", ["score", "distresses", "notes", "raw_text"]
        )

        pci_scores = {
            "gs://bucket/frame1.jpg": pci_result(
                score=85.5,
                distresses=["alligator cracking"],
                notes="moderate severity",
                raw_text='{"pci_score": 85.5, "distresses": ["alligator cracking"], "notes": "moderate severity"}',
            ),
            "gs://bucket/frame2.jpg": pci_result(
                score=90.0,
                distresses=[],
                notes="",
                raw_text='{"pci_score": 90.0, "distresses": [], "notes": ""}',
            ),
        }

        # Step 2: Suppress print output
        with patch("builtins.print"):
            # Step 3: Call the method under test
            self.db_manager.store_pci_data(pci_scores)

        # Step 4: Check SQL query parameters (ignore whitespace in SQL string)
        expected_params = [
            (
                85.5,
                '{"pci_score": 85.5, "distresses": ["alligator cracking"], "notes": "moderate severity"}',
                ["alligator cracking"],
                "moderate severity",
                "frame1.jpg",
            ),
            (
                90.0,
                '{"pci_score": 90.0, "distresses": [], "notes": ""}',
                [],
                "",
                "frame2.jpg",
            ),
        ]

        actual_params = [
            call.args[1] for call in self.mock_cursor.execute.call_args_list
        ]
        self.assertEqual(actual_params, expected_params)

        # Step 5: Commit should be called once
        self.mock_conn.commit.assert_called_once()

        # Step 6: Rollback should not be called
        self.mock_conn.rollback.assert_not_called()

    def test_store_pci_data_rollback_on_error(self):
        """
        Test that store_pci_data:
            - Calls rollback if an exception is raised during SQL execution.
            - A rollback on error is a database operation that undoes any changes made during the transaction.
            - Does not call commit on error.
        Steps:
            1. Prepare a fake PCI scores dictionary.
            2. Set cursor.execute to raise an Exception.
            3. Patch print to suppress output.
            4. Call store_pci_data.
            5. Assert that rollback is called, commit is not.
        """
        pci_scores = {"gs://bucket/frame1.jpg": 88.0}
        # Step 2: Simulate an error on execute
        self.mock_cursor.execute.side_effect = Exception("Database error")

        # Step 3: Suppress print output
        with patch("builtins.print"):
            # Step 4: Call the method under test
            self.db_manager.store_pci_data(pci_scores)

        # Step 5: Assert rollback is called, commit is not
        self.mock_conn.rollback.assert_called_once()
        self.mock_conn.commit.assert_not_called()


"""
Will execute all the test cases defined in this module when run directly.
"""
if __name__ == "__main__":
    unittest.main()

import os


def create_output_folder(folder_name):
    """
    Creates a directory to store extracted frames if it does not already exist.
    Args:
        folder_name (str): Name of the folder to create.
    """
    # Check if the folder already exists, if not, create it
    if not os.path.exists(folder_name):
        os.makedirs(folder_name)

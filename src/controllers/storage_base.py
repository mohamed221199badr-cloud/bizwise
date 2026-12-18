import os
import random
import string

from helpers.config import get_settings


class StorageBase:
    def __init__(self):
        self.app_settings = get_settings()
        self.base_dir = os.path.dirname(os.path.dirname(__file__))
        files_dir = self.app_settings.FILES_DIR
        self.files_dir = files_dir if os.path.isabs(files_dir) else os.path.join(self.base_dir, files_dir)

    def random_token(self, length: int = 12) -> str:
        return "".join(random.choices(string.ascii_lowercase + string.digits, k=length))

import os

from .base_controller import BaseController


class StorageBase(BaseController):
    def __init__(self):
        super().__init__()
        self.base_dir = os.path.dirname(os.path.dirname(__file__))
        files_dir = self.app_settings.FILES_DIR
        self.files_dir = files_dir if os.path.isabs(files_dir) else os.path.join(self.base_dir, files_dir)


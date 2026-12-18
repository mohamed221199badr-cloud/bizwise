import os
import re

from fastapi import UploadFile

from models import ResponseSignal

from .storage_base import StorageBase
from .business_workspace import BusinessWorkspace


class CustomerFileIntake(StorageBase):
    def __init__(self):
        super().__init__()
        self.size_scale = 1048576  # convert MB to bytes

    def check_customer_file(self, file: UploadFile):
        if file.content_type not in self.app_settings.CUSTOMER_FILE_TYPES:
            return False, ResponseSignal.FILE_TYPE_NOT_SUPPORTED.value

        if file.size is not None and file.size > self.app_settings.CUSTOMER_FILE_MAX_MB * self.size_scale:
            return False, ResponseSignal.FILE_SIZE_EXCEEDED.value

        return True, ResponseSignal.FILE_VALIDATED.value

    def reserve_storage_path(self, orig_file_name: str, business_id: str):
        business_path = BusinessWorkspace().workspace_path(business_id=business_id)
        cleaned_file_name = self.safe_display_name(orig_file_name=orig_file_name)

        while True:
            random_key = self.random_token()
            file_id = random_key + "_" + cleaned_file_name
            new_file_path = os.path.join(business_path, file_id)
            if not os.path.exists(new_file_path):
                return new_file_path, file_id

    def safe_display_name(self, orig_file_name: str) -> str:
        cleaned_file_name = re.sub(r"[^\w.]", "", orig_file_name.strip())
        return cleaned_file_name.replace(" ", "_") or "customers"

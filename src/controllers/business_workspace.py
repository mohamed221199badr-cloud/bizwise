import os
import re

from .storage_base import StorageBase


class BusinessWorkspace(StorageBase):
    BUSINESS_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]+$")

    def workspace_path(self, business_id: str) -> str:
        if not self.BUSINESS_ID_PATTERN.fullmatch(business_id):
            raise ValueError("business_id_not_valid")

        business_dir = os.path.join(self.files_dir, business_id)
        os.makedirs(business_dir, exist_ok=True)
        return business_dir

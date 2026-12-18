from enum import Enum


class IntakeSignal(Enum):
    FILE_ACCEPTED = "customer_file_accepted"
    TYPE_REJECTED = "customer_file_type_rejected"
    TOO_LARGE = "customer_file_too_large"
    RECEIVED = "customer_file_received"
    RECEIVE_FAILED = "customer_file_receive_failed"
    BUSINESS_ID_NOT_VALID = "business_id_not_valid"

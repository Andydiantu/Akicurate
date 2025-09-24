from datetime import datetime

import hl7
import pytest

from akicurate.schema import (
    AdmitMessage,
    DischargeMessage,
    ResultMessage,
    validate_hl7_message,
)


def create_hl7_message(segments) -> hl7.Message:
    """Helper function to create HL7 messages for testing"""
    return hl7.parse_hl7("\r".join(segments))  # type: ignore


def test_validate_admit_message():
    # Create a sample ADT^A01 message
    message = create_hl7_message(
        ["MSH|^~\\&|||||20240301||ADT^A01", "PID|||12345||Doe^John||19900101|M"]
    )

    result = validate_hl7_message(message)

    assert isinstance(result, AdmitMessage)
    assert result.patient_id == 12345
    assert result.sex == "M"
    assert result.birth_date == datetime(1990, 1, 1)
    assert isinstance(result.age, int)


def test_validate_test_result_message():
    # Create a sample ORU^R01 message
    message = create_hl7_message(
        [
            "MSH|^~\\&|||||20240301||ORU^R01",
            "PID|||12345",
            "OBR|||||||20240301123000",
            "OBX|||||98.6",
        ]
    )

    result = validate_hl7_message(message)

    assert isinstance(result, ResultMessage)
    assert result.patient_id == 12345
    assert result.test_timestamp == datetime(2024, 3, 1, 12, 30, 0)
    assert result.test_value == 98.6


def test_validate_discharge_message():
    # Create a sample ADT^A03 message
    message = create_hl7_message(["MSH|^~\\&|||||20240301||ADT^A03", "PID|||12345"])

    result = validate_hl7_message(message)

    assert isinstance(result, DischargeMessage)
    assert result.patient_id == 12345


def test_invalid_message_type():
    # Create a message with an invalid type
    message = create_hl7_message(
        ["MSH|^~\\&|||||20240301||INVALID_TYPE", "PID|||12345"]
    )

    with pytest.raises(ValueError, match="Invalid message type: INVALID_TYPE"):
        validate_hl7_message(message)


def test_invalid_date_format():
    # Create a message with invalid date format
    message = create_hl7_message(
        ["MSH|^~\\&|||||20240301||ADT^A01", "PID|||12345||Doe^John||INVALID_DATE|M"]
    )

    with pytest.raises(ValueError, match="Invalid date format"):
        validate_hl7_message(message)


def test_invalid_test_value():
    # Create a message with invalid test value
    message = create_hl7_message(
        [
            "MSH|^~\\&|||||20240301||ORU^R01",
            "PID|||12345",
            "OBR|||||||20240301123000",
            "OBX|||||NOT_A_NUMBER",
        ]
    )

    with pytest.raises(ValueError):
        validate_hl7_message(message)

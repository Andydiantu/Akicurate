#!/usr/bin/env python3

from datetime import datetime as datetime
from typing import Annotated, Any, Literal

from hl7 import Message
from pydantic import BaseModel, BeforeValidator, computed_field

from akicurate.metrics import error_counter


def validate_date(value: Any, format: str) -> datetime:
    """
    Automatically validate and convert date strings to datetime.
    """
    try:
        return datetime.strptime(value, format)
    except (ValueError, TypeError):
        raise ValueError("Invalid date format")


class AdmitMessage(BaseModel):
    """
    ADT^A01 message data model.
    """

    patient_id: int
    birth_date: Annotated[
        datetime, BeforeValidator(lambda v: validate_date(v, "%Y%m%d"))
    ]
    sex: Literal["M", "F"]

    @computed_field
    @property
    def age(self) -> int:
        # https://stackoverflow.com/a/9754466
        today = datetime.today()
        return (
            today.year
            - self.birth_date.year
            - ((today.month, today.day) < (self.birth_date.month, self.birth_date.day))
        )


class ResultMessage(BaseModel):
    """
    ORU^R01 message data model.
    """

    patient_id: int
    test_timestamp: Annotated[
        datetime, BeforeValidator(lambda v: validate_date(v, "%Y%m%d%H%M%S"))
    ]
    test_value: float


class DischargeMessage(BaseModel):
    """
    ADT^A03 message data model.
    """

    patient_id: int


@error_counter.labels(type="validation").count_exceptions()
def validate_hl7_message(
    message: Message,
) -> AdmitMessage | ResultMessage | DischargeMessage:
    """
    Validate and convert HL7 messages to the appropriate data model.
    """
    message_type = str(message.segment("MSH")[9][0])
    patient_id = int(message.segment("PID")[3][0])

    if message_type == "ADT^A01":
        return AdmitMessage(
            patient_id=patient_id,
            sex=message.segment("PID")[8][0],
            birth_date=message.segment("PID")[7][0],
        )
    elif message_type == "ORU^R01":
        return ResultMessage(
            patient_id=patient_id,
            test_timestamp=message.segment("OBR")[7][0],
            test_value=float(message.segment("OBX")[5][0]),
        )
    elif message_type == "ADT^A03":
        return DischargeMessage(
            patient_id=patient_id,
        )
    else:
        raise ValueError(f"Invalid message type: {message_type}")

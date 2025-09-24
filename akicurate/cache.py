import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Literal

import pandas as pd
from sortedcontainers import SortedDict

logger = logging.getLogger(__name__)

patient_record: dict[int, tuple[int, Literal["M", "F"]]] = {}
test_record: dict[int, SortedDict[datetime, float]] = {}  # type: ignore
last_k_tests = 7

dataset_path = os.getenv("DATASET_PATH")
if dataset_path is None:
    dataset_path = Path(__file__).parent.parent / "state"
else:
    dataset_path = Path(dataset_path)

patient_data_file_path = dataset_path / "patient_data.csv"
test_data_file_path = dataset_path / "test_data.csv"


def add_patient(
    patient_id: int, age: int, sex: Literal["M", "F"], write_to_file: bool
) -> None:
    """
    Add a patient to the record.

    Args:
        patient_id: The patient's ID number
        age: Patient's age
        sex: Patient's sex ('M' or 'F')
        write_to_file: Whether to persist the patient data to file
    """
    patient_record[patient_id] = (age, sex)

    if write_to_file:
        with open(patient_data_file_path, "a") as f:
            f.write(f"{patient_id},{age},{sex}\n")


def add_test(
    patient_id: int,
    test_timestamp: datetime,
    test_value: float,
    write_to_file: bool,
) -> None:
    """
    Add a test result for a patient and keep the latest k tests.
    """
    if patient_id not in test_record:
        test_record[patient_id] = SortedDict()
    test_record[patient_id][test_timestamp] = test_value

    if len(test_record[patient_id]) > last_k_tests:
        test_record[patient_id].popitem(0)

    if write_to_file:
        with open(test_data_file_path, "a") as f:
            f.write(f"{patient_id},{test_timestamp},{test_value}\n")


def get_most_recent_tests(patient_id: int) -> list[float]:
    """
    Get the latest tests results for a patient, ordered from oldest to latest.
    """
    most_recent_tests = list(test_record[patient_id].values())
    # Pad with zeros if there are less than k tests
    most_recent_tests = [0.0] * (
        last_k_tests - len(most_recent_tests)
    ) + most_recent_tests
    return most_recent_tests


def discharge_patient(patient_id: int):
    """
    Discharge a patient from the record.
    """
    # TODO: Handle patient discharge
    # patient_record.pop(message.patient_id, None)
    # test_record.pop(message.patient_id, None)
    ...


def load_from_storage(storage_path: str):
    if not (patient_data_file_path.exists() and test_data_file_path.exists()):
        logger.info("Loading from history")
        df = pd.read_csv(storage_path)
        batch_string = ""
        for _, row in df.iterrows():
            mrn = int(row["mrn"])  # type: ignore
            for i in range((len(df.columns) - 1) // 2):
                date_col = f"creatinine_date_{i}"
                result_col = f"creatinine_result_{i}"
                date_val = row[date_col]
                result_val = row[result_col]
                if pd.isna(date_val) or pd.isna(result_val):
                    continue
                test_timestamp = datetime.fromisoformat(date_val)  # type: ignore
                test_value = float(result_val)  # type: ignore
                add_test(mrn, test_timestamp, test_value, write_to_file=False)

                batch_string += f"{mrn},{test_timestamp},{test_value}\n"

        with open(test_data_file_path, "w") as f:
            f.write(batch_string)

    else:
        logger.info("Loading from storage")
        with open(patient_data_file_path, "r") as f:
            for line in f:
                mrn, age, sex = line.strip().split(",")
                patient_record[int(mrn)] = (int(age), sex)  # type: ignore

        with open(test_data_file_path, "r") as f:
            for line in f:
                mrn, test_timestamp, test_value = line.strip().split(",")
                add_test(
                    patient_id=int(mrn),
                    test_timestamp=datetime.fromisoformat(test_timestamp),
                    test_value=float(test_value),
                    write_to_file=False,
                )

        new_patient_lines = ""
        for patient_id, (age, sex) in patient_record.items():
            new_patient_lines += f"{patient_id},{age},{sex}\n"

        with open(patient_data_file_path, "w") as f:
            f.write(new_patient_lines)

        new_test_lines = ""
        for patient_id, tests in test_record.items():
            for test_timestamp, test_value in tests.items():
                new_test_lines += f"{patient_id},{test_timestamp},{test_value}\n"

        with open(test_data_file_path, "w") as f:
            f.write(new_test_lines)

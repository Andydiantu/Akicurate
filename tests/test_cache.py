from datetime import datetime

import pytest

from akicurate.cache import (
    add_patient,
    add_test,
    get_most_recent_tests,
    load_from_storage,
    patient_record,
    test_record,
)


@pytest.fixture
def setup_storage(tmp_path, monkeypatch):
    """Setup temporary storage path for tests"""
    monkeypatch.setattr("akicurate.cache.dataset_path", tmp_path)
    monkeypatch.setattr(
        "akicurate.cache.patient_data_file_path", tmp_path / "patient_data.csv"
    )
    monkeypatch.setattr(
        "akicurate.cache.test_data_file_path", tmp_path / "test_data.csv"
    )
    return tmp_path


@pytest.fixture
def setup_patient(setup_storage):
    patient_id = 12345
    age = 45
    sex = "M"
    add_patient(patient_id, age, sex, write_to_file=False)
    yield patient_id
    # Cleanup
    patient_record.clear()
    test_record.clear()


def test_add_patient():
    patient_id = 12345
    age = 45
    sex = "M"
    add_patient(patient_id, age, sex, write_to_file=False)

    assert patient_id in patient_record
    assert patient_record[patient_id] == (age, sex)


def test_add_test(setup_patient):
    patient_id = setup_patient
    timestamp1 = datetime(2024, 1, 1, 10, 0)
    timestamp2 = datetime(2024, 1, 2, 10, 0)

    add_test(patient_id, timestamp1, 1.5, write_to_file=False)
    add_test(patient_id, timestamp2, 2.0, write_to_file=False)

    assert len(test_record[patient_id]) == 2
    assert test_record[patient_id][timestamp1] == 1.5
    assert test_record[patient_id][timestamp2] == 2.0


def test_get_most_recent_tests_with_padding(setup_patient):
    patient_id = setup_patient

    # test out of order timestamps
    add_test(patient_id, datetime(2024, 1, 1, 10, 3), 3.0, write_to_file=False)
    add_test(patient_id, datetime(2024, 1, 1, 10, 1), 1.0, write_to_file=False)
    add_test(patient_id, datetime(2024, 1, 1, 10, 2), 2.0, write_to_file=False)

    results = get_most_recent_tests(patient_id)
    assert len(results) == 7  # last_k_tests
    assert results == [0.0] * 4 + [1.0, 2.0, 3.0]


def test_get_most_recent_tests_limit(setup_patient):
    patient_id = setup_patient
    # Test more than 7 tests
    for i in range(1, 9):
        timestamp = datetime(2024, 1, 1, 10, i)
        add_test(patient_id, timestamp, float(i), write_to_file=False)

    # test outdated timestamp
    add_test(patient_id, datetime(2024, 1, 1, 10, 0), 10.0, write_to_file=False)

    results = get_most_recent_tests(patient_id)
    assert len(results) == 7  # last_k_tests
    assert results == [2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0]

    # test duplicated timestamp
    add_test(
        patient_id, datetime(2024, 1, 1, 10, 2), 2.5, write_to_file=False
    )  # with updated value
    add_test(patient_id, datetime(2024, 1, 1, 10, 3), 3.0, write_to_file=False)

    results = get_most_recent_tests(patient_id)
    assert results == [2.5, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0]


def test_load_from_storage(setup_storage):
    # Create a test CSV file
    csv_content = """mrn,creatinine_date_0,creatinine_result_0,creatinine_date_1,creatinine_result_1
12345,2024-01-01T10:00:00,1.5,2024-01-02T10:00:00,2.0
"""
    csv_path = setup_storage / "history_data.csv"
    csv_path.write_text(csv_content)

    load_from_storage(str(csv_path))

    assert 12345 in test_record
    assert len(test_record[12345]) == 2

    test_data_file_path = setup_storage / "test_data.csv"
    assert test_data_file_path.exists()

    assert (
        str(datetime.fromisoformat("2024-01-01T10:00:00"))
        in test_data_file_path.read_text()
    )


def test_discharge_patient(setup_patient):
    # TODO: test discharge patient once implemented
    ...

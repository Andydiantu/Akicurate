# Akicurate: HL7 Patient Monitoring and AKI Prediction System

Akicurate is a Python-based system designed for processing HL7 messages, managing patient data in an SQLite database (with an additional in-memory snapshot using pandas), and making risk predictions (e.g., for Acute Kidney Injury) based on patient test results. The system uses asynchronous communication with an HL7 simulator, performs data validation with Pydantic, and logs changes to patient admission and test results.

## Project Structure

- **akicurate/**
  - **main.py**  
    The entry point for the HL7 client. This script parses command-line arguments, establishes a connection to the HL7 simulator, processes incoming HL7 messages, and triggers predictions and alerts.
  
  - **database_manager.py**  
    Contains the `DatabaseManager` class, which is responsible for:
    - Creating and managing the SQLite database.
    - Importing test results from a CSV file.
    - Creating and updating the patient and test results tables.
    - Maintaining an in-memory pandas DataFrame snapshot for admitted patients.
  
  - **schema.py**  
    Defines data models using Pydantic for various HL7 message types (e.g., ADT^A01 for admissions, ORU^R01 for test results, ADT^A03 for discharges). This module ensures that incoming messages have proper types and formats.
  
  - **inference.py**  
    Contains the logic or wrappers for the predictive model that uses patient details (age, sex, and test results) to make predictions (e.g., AKI risk). *(Note: Details of the prediction methodology may vary.)*

- **lite/**
  - Contains a simplified version of the main application (e.g., `lite/main.py`), offering a lightweight approach to process HL7 messages if full functionality is not needed.

- **tests/**
  - Contains unit tests for the system implemented in `pytest`.

- **data/**  
  *(Optional/Generated)*  
  This folder can be used to store CSV files containing test history and the SQLite database file when running the application.

## Prerequisites

- Python 3.9 or higher
- Required Python packages (install using pip):
  - `pandas`
  - `pydantic`
  - `httpx`
  - `hl7` (for MLLP handling)
  - `torch`
  - `pytest`
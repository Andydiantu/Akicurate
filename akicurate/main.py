import argparse
import asyncio
import logging
import os
import signal
from datetime import datetime

import httpx
import uvloop
from hl7 import Message
from hl7.mllp import HL7StreamWriter, InvalidBlockError, open_hl7_connection
from prometheus_async import aio
from prometheus_async.aio.web import start_http_server

from akicurate.cache import (
    add_patient,
    add_test,
    discharge_patient,
    get_most_recent_tests,
    load_from_storage,
    patient_record,
)
from akicurate.inference import predict
from akicurate.metrics import (
    alert_status,
    error_counter,
    message_processing_time,
    messages_counter,
)
from akicurate.schema import (
    AdmitMessage,
    DischargeMessage,
    ResultMessage,
    validate_hl7_message,
)

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

pager_address = os.getenv("PAGER_ADDRESS", "127.0.0.1:8441")
client = httpx.AsyncClient(
    base_url=f"http://{pager_address}",
    headers={"Content-Type": "text/plain"},
    transport=httpx.AsyncHTTPTransport(
        retries=2,
    ),
    timeout=1.0,
)
hl7_writer: HL7StreamWriter | None = None
writer_lock = asyncio.Lock()
mllp_conn = asyncio.Event()


async def send_alert(patient_id: int, test_timestamp: datetime) -> bool:
    """
    Send an alert to the pager.
    """

    content = f"{patient_id},{test_timestamp.strftime('%Y%m%d%H%M%S')}"
    try:
        response = await client.post("/page", content=content)
        response.raise_for_status()

        logger.info(f"Alert sent for {patient_id}'s test at {test_timestamp}")
        alert_status.labels(status="success").inc()
        return True
    except httpx.TimeoutException:
        logger.error(f"Timeout sending alert for {patient_id} at {test_timestamp}")
        alert_status.labels(status="timeout").inc()
    except httpx.HTTPStatusError as e:
        logger.error(f"HTTP error occurred: {e}")
        alert_status.labels(status="http_error").inc()
    except Exception as e:
        logger.error(f"Error sending alert for {patient_id} at {test_timestamp}: {e}")
        alert_status.labels(status="other_error").inc()
    return False


async def send_ack(message: Message) -> None:
    """
    Send an ACK to the simulator.
    """
    ack = message.create_ack()
    async with writer_lock:
        await mllp_conn.wait()
        if hl7_writer is not None:
            hl7_writer.writemessage(ack)
            await hl7_writer.drain()


@aio.time(message_processing_time)
async def process_message(raw_message: Message) -> None:
    """
    Process an HL7 message, update the patient and test records, and return
    whether to send ACK or not.
    """

    try:
        message = validate_hl7_message(raw_message)
    except Exception as e:
        logger.error(f"Error validating HL7 message: {e}")
        return None

    if isinstance(message, AdmitMessage):
        add_patient(message.patient_id, message.age, message.sex, write_to_file=True)
        messages_counter.labels(type="admit").inc()
    elif isinstance(message, ResultMessage):
        add_test(
            patient_id=message.patient_id,
            test_timestamp=message.test_timestamp,
            test_value=message.test_value,
            write_to_file=True,
        )
        messages_counter.labels(type="result").inc()

        if message.patient_id not in patient_record:
            logger.warning(f"Patient not admitted: {message.patient_id}")
            return None

        results = get_most_recent_tests(message.patient_id)
        if predict(
            age=patient_record[message.patient_id][0],
            sex=patient_record[message.patient_id][1],
            results=results,
        ):
            alert_success = await send_alert(message.patient_id, message.test_timestamp)
            if alert_success is False:
                return None
    elif isinstance(message, DischargeMessage):
        discharge_patient(message.patient_id)
        messages_counter.labels(type="discharge").inc()

    return await send_ack(raw_message)


async def connect_to_simulator(host: str, port: int):
    """Establish and maintain MLLP connection with the HL7 simulator."""
    global hl7_writer
    while True:
        try:
            hl7_reader, hl7_writer = await asyncio.wait_for(
                open_hl7_connection(host, port),
                timeout=10,
            )
            mllp_conn.set()

            logger.info(f"Connected to simulator at {host}:{port}")
            while True:
                try:
                    message: Message = await hl7_reader.readmessage()  # type: ignore
                    asyncio.create_task(process_message(message))
                except InvalidBlockError as e:
                    logger.warning(f"Invalid message received: {e}")
                    error_counter.labels(type="malformed").inc()
                    continue
        except (
            ConnectionError,
            asyncio.IncompleteReadError,
            asyncio.TimeoutError,
        ) as e:
            logger.error(f"Connection error to simulator: {e}")
            error_counter.labels(type="disconnect").inc()
            await asyncio.sleep(1)  # try to reconnect
            continue
        except (KeyboardInterrupt, asyncio.CancelledError, Exception) as e:
            raise e
        finally:
            mllp_conn.clear()  # no task can access hl7_writer until connection reset
            if (hl7_writer is not None) and (hl7_writer.is_closing() is False):
                hl7_writer.close()
                await hl7_writer.wait_closed()
            logger.info("Disconnected from simulator")


async def main():
    """Main entry point - parse arguments and start the HL7 client."""
    parser = argparse.ArgumentParser(description="HL7 Simulator Client")
    parser.add_argument(
        "--csv",
        dest="csv_file",
        type=str,
        help="Path to CSV file containing history of creatinine test data",
        default="data/history.csv",
    )
    args = parser.parse_args()
    load_from_storage(args.csv_file)

    prometheus_port = int(os.getenv("PROMETHEUS_PORT", "8000"))
    prometheus_server = await start_http_server(port=prometheus_port)
    logger.info(f"Prometheus metrics server started on port {prometheus_port}")

    server_address = os.getenv("MLLP_ADDRESS", "127.0.0.1:8440")
    host, port_str = server_address.split(":")
    port = int(port_str)

    connection_task = asyncio.create_task(connect_to_simulator(host, port))
    loop = asyncio.get_running_loop()
    # Cancel the connection task on SIGTERM/SIGINT
    loop.add_signal_handler(signal.SIGTERM, connection_task.cancel)
    loop.add_signal_handler(signal.SIGINT, connection_task.cancel)

    try:
        await connection_task
    except asyncio.CancelledError:
        logger.info("SIGTERM received")
        error_counter.labels(type="sigterm").inc()
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        error_counter.labels(type="unexpected").inc()
        raise e
    finally:
        logger.info("Gracefully shutting down")
        tasks = [t for t in asyncio.all_tasks() if t is not asyncio.current_task()]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        await client.aclose()
        await prometheus_server.close()


if __name__ == "__main__":
    uvloop.run(main())

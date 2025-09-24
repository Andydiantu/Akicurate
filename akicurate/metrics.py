from prometheus_client import Counter, Gauge, Histogram

MESSAGE_TYPES = ["admit", "result", "discharge"]
ALERT_STATUS_TYPES = ["success", "http_error", "timeout", "other_error"]
ERROR_TYPES = ["validation", "sigterm", "unexpected", "disconnect", "malformed"]

alert_status = Counter("alert_status", "Alert status counter", labelnames=["status"])
for status in ALERT_STATUS_TYPES:
    alert_status.labels(status=status)

error_counter = Counter("error_counter", "Error counter", labelnames=["type"])
for error_type in ERROR_TYPES:
    error_counter.labels(type=error_type)

messages_counter = Counter("messages_counter", "Messages counter", labelnames=["type"])
for message_type in MESSAGE_TYPES:
    messages_counter.labels(type=message_type)

message_processing_time = Histogram(
    "message_processing_seconds",
    "Time spent processing messages",
    buckets=(0.001, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 1.5, 2, 2.5, 3),
)


def get_prediction_rate():
    messages_count = sum(
        messages_counter.labels(type=t)._value.get() for t in MESSAGE_TYPES
    )

    if messages_count > 0:
        alerts_count = sum(
            alert_status.labels(status=s)._value.get() for s in ALERT_STATUS_TYPES
        )
        return alerts_count / messages_count
    return 0


prediction_rate = Gauge("prediction_rate", "Prediction rate, can be non-integer")
prediction_rate.set_function(get_prediction_rate)

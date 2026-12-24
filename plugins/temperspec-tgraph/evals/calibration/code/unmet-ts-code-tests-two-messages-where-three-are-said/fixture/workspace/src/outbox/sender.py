"""Sending what is queued."""


def send_all(queue, transport):
    for message in queue:
        try:
            transport(message["to"])
            message["state"] = "sent"
        except OSError:
            message["state"] = "failed"
    return queue

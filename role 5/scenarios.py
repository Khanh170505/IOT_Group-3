"""Run only after timing checks, with exclusive access to iaq-test."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import json
import subprocess
import sys
import time

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from test_stack import ROOT, COMPOSE, SECRETS, URL, MQTT_PORT
from verify_integration import Device

ca = SECRETS / 'ca.crt'
devices = json.loads((SECRETS / 'credentials.json').read_text(encoding='utf-8-sig'))['Devices']
assert len(devices) == 10


def connect(d):
    return Device(d['Username'], d['Password'], ca, 'localhost', MQTT_PORT)


def health():
    return requests.get(URL + '/healthz', verify=str(ca), timeout=5).json()


def burst(d):
    client = connect(d)
    try:
        gate.wait(timeout=20)
        start = time.monotonic()
        ack = client.stored(client.report())
        assert ack['status'] == 'stored' and not ack['duplicate']
        return start, time.monotonic()
    finally:
        client.close()


if __name__ == '__main__':
    assert health()['mqtt']
    client = connect(devices[0])
    try:
        count = len(client.acks)
        client.send('{"temperature_c":')
        time.sleep(2)
        assert len(client.acks) == count
        assert client.stored(client.report())['status'] == 'stored'
        print('Malformed JSON: no ACK in 2 s, next valid report stored')
    finally:
        client.close()
    gate = Barrier(len(devices))
    with ThreadPoolExecutor(max_workers=10) as pool:
        times = list(pool.map(burst, devices))
    print('Stored', len(times), 'reports in', round(max(t[1] for t in times) - min(t[0] for t in times), 3), 's')
    try:
        subprocess.run(COMPOSE + ['stop', 'mosquitto'], cwd=ROOT, check=True)
        time.sleep(3)
        assert health()['mqtt'] is False
    finally:
        subprocess.run(COMPOSE + ['start', 'mosquitto'], cwd=ROOT, check=True)
    for _ in range(60):
        if health()['mqtt']:
            break
        time.sleep(1)
    assert health()['status'] == 'ok'
    client = connect(devices[0])
    try:
        assert client.stored(client.report())['status'] == 'stored'
        print('Broker outage detected, health recovered, new report stored')
    finally:
        client.close()

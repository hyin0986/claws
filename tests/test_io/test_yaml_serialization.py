from random import randint

import numpy as np

from claws.data._abort_dump import AbortDump
from claws.data._trigger_cfg import (
    Enabled,
    ThresholdTriggerCfg,
    TimeOverThresholdTriggerCfg,
    TriggerControlCfg,
    TriggerDirection,
)
from claws.data._versions import Versions
from claws.definitions import DEVICE_MAX_BUFFER_SIZE
from claws.io import YAMLDeserializer, YAMLSerializer


def _gen_waveform_uniform_random():
    return np.random.randint(
                low=np.iinfo(np.int16).min,
                high=np.iinfo(np.int16).max,
                size=DEVICE_MAX_BUFFER_SIZE,
                dtype=np.int16,
            )

def _gen_wavefrom_gaussian(mean: float = np.iinfo(np.uint16).max / 2, stddev: float = 10):
    ret = np.random.normal(loc=mean, scale=stddev, size=DEVICE_MAX_BUFFER_SIZE)
    np.clip(ret, np.iinfo(np.uint16).min, np.iinfo(np.uint16).max, ret)
    return ret.astype(np.uint16)

def _gen_expected() -> AbortDump:
    return AbortDump(
        versions=Versions(
            fpga_version=randint(0, 0xFFFF_FFFF),
            rogue_version=hex(randint(0, 0xFFFF_FFFF)),
            fpga_commit_sha=hex(randint(0, 0xFFFF_FFFF)),
        ),
        trigger_ctrl=TriggerControlCfg(
            trigger_delay=Enabled(randint(0, 1)),
        ),
        threshold_cfgs=[
            ThresholdTriggerCfg(
                trigger_threshold=randint(0, 0xFFFF),
                hysteresis=randint(0, 0xFFFF),
                enable_hysteresis=Enabled(randint(0, 1)),
                arm=Enabled(randint(0, 1)),
                keep_rearming=Enabled(randint(0, 1)),
                trigger_direction=TriggerDirection(randint(0, 1)),
                enable_trigger_output=Enabled(randint(0, 1)),
            ),
            ThresholdTriggerCfg(
                trigger_threshold=randint(0, 0xFFFF),
                hysteresis=randint(0, 0xFFFF),
                enable_hysteresis=Enabled(randint(0, 1)),
                arm=Enabled(randint(0, 1)),
                keep_rearming=Enabled(randint(0, 1)),
                trigger_direction=TriggerDirection(randint(0, 1)),
                enable_trigger_output=Enabled(randint(0, 1)),
            ),
        ],
        time_over_threshold_cfgs=[
            TimeOverThresholdTriggerCfg(
                trigger_threshold=randint(0, 0xFFFF),
                hysteresis=randint(0, 0xFFFF),
                enable_hysteresis=Enabled(randint(0, 1)),
                arm=Enabled(randint(0, 1)),
                keep_rearming=Enabled(randint(0, 1)),
                trigger_direction=TriggerDirection(randint(0, 1)),
                duration_threshold=randint(0, 0xFFFF_FFFF),
                enable_trigger_output=Enabled(randint(0, 1)),
            ),
            TimeOverThresholdTriggerCfg(
                trigger_threshold=randint(0, 0xFFFF),
                hysteresis=randint(0, 0xFFFF),
                enable_hysteresis=Enabled(randint(0, 1)),
                arm=Enabled(randint(0, 1)),
                keep_rearming=Enabled(randint(0, 1)),
                trigger_direction=TriggerDirection(randint(0, 1)),
                duration_threshold=randint(0, 0xFFFF_FFFF),
                enable_trigger_output=Enabled(randint(0, 1)),
            ),
        ],
        waveforms=[
            _gen_wavefrom_gaussian(), _gen_wavefrom_gaussian()
        ],
    )


def test_deserializer(scans: int = 1000) -> None:
    serializer = YAMLSerializer(compress=True)
    deserializer = YAMLDeserializer(compressed=True)
    uncompressed = YAMLSerializer(compress=False)
    for _ in range(scans):
        expected = _gen_expected()

        payload = serializer.serialize(expected)
        uncompressed_payload = uncompressed.serialize(expected)

        print(len(payload), len(uncompressed_payload))

        received = deserializer.deserialize(payload)

        assert expected.versions == received.versions

        assert expected.trigger_ctrl == received.trigger_ctrl

        for exp, rec in zip(expected.threshold_cfgs, received.threshold_cfgs):
            assert exp == rec

        for exp, rec in zip(
            expected.time_over_threshold_cfgs,
            received.time_over_threshold_cfgs,
        ):
            assert exp == rec

        for exp, rec in zip(
            expected.waveforms,
            received.waveforms,
        ):
            assert exp.shape == rec.shape
            assert (exp == rec).all()


if __name__ == "__main__":
    import time

    start = time.perf_counter()
    test_deserializer(1000)
    end = time.perf_counter()
    print((end - start) / 1000)

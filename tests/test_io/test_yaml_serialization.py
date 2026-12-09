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
from claws.definitions import DEVICE_MAX_BUFFER_SIZE
from claws.io import YAMLDeserializer, YAMLSerializer


def _gen_expected() -> AbortDump:
    return AbortDump(
        trigger_ctrl=TriggerControlCfg(
            enable_threshold=Enabled(randint(0, 1)),
            enable_time_over_threshold=Enabled(randint(0, 1)),
            enable_channel_0=Enabled(randint(0, 1)),
            enable_channel_1=Enabled(randint(0, 1)),
        ),
        threshold_cfgs=[
            ThresholdTriggerCfg(
                trigger_threshold=randint(0, 0xFFFF),
                hysteresis=randint(0, 0xFFFF),
                enable_hysteresis=Enabled(randint(0, 1)),
                arm=Enabled(randint(0, 1)),
                keep_rearming=Enabled(randint(0, 1)),
                trigger_direction=TriggerDirection(randint(0, 1)),
            ),
            ThresholdTriggerCfg(
                trigger_threshold=randint(0, 0xFFFF),
                hysteresis=randint(0, 0xFFFF),
                enable_hysteresis=Enabled(randint(0, 1)),
                arm=Enabled(randint(0, 1)),
                keep_rearming=Enabled(randint(0, 1)),
                trigger_direction=TriggerDirection(randint(0, 1)),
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
            ),
            TimeOverThresholdTriggerCfg(
                trigger_threshold=randint(0, 0xFFFF),
                hysteresis=randint(0, 0xFFFF),
                enable_hysteresis=Enabled(randint(0, 1)),
                arm=Enabled(randint(0, 1)),
                keep_rearming=Enabled(randint(0, 1)),
                trigger_direction=TriggerDirection(randint(0, 1)),
                duration_threshold=randint(0, 0xFFFF_FFFF),
            ),
        ],
        waveforms=[
            np.random.randint(
                low=np.iinfo(np.int16).min,
                high=np.iinfo(np.int16).max,
                size=DEVICE_MAX_BUFFER_SIZE,
                dtype=np.int16,
            ),np.random.randint(
                            low=np.iinfo(np.int16).min,
                            high=np.iinfo(np.int16).max,
                            size=DEVICE_MAX_BUFFER_SIZE,
                            dtype=np.int16,
                        ),
        ],
    )


def test_deserializer(scans: int = 1000) -> None:
    serializer = YAMLSerializer(compress=True)
    deserializer = YAMLDeserializer(compressed=True)
    for _ in range(scans):
        expected = _gen_expected()
        payload = serializer.serialize(expected)
        received = deserializer.deserialize(payload)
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

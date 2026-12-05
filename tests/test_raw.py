from __future__ import annotations

import json
from unittest.mock import Mock

import pytest
from modbus_connection import IllegalDataAddressError, IllegalDataValueError
from modbus_connection.mock import MockModbusConnection, MockModbusUnit

from alfen_modbus import AlfenCharger

STATION_ADDRESSES = [*range(100, 179), *range(1100, 1106)]
SCN_ADDRESSES = list(range(1400, 1432))
SERIAL_ADDRESSES = list(range(157, 168))


async def test_read_raw_every_unit(connection: MockModbusConnection) -> None:
    charger = AlfenCharger(connection.for_unit)
    raw = await charger.async_read_raw()
    assert list(raw) == ["200", "1", "2"]
    assert list(raw["200"]) == ["holding"]
    assert list(raw["200"]["holding"]) == [*STATION_ADDRESSES, *SCN_ADDRESSES]
    assert raw["200"]["holding"][157] == 0x4143  # "AC"
    assert raw["1"]["holding"][1215] == 3
    assert raw["1"] == raw["2"]
    assert raw["1"]["holding"].keys() == {*range(300, 426), *range(1200, 1216)}


async def test_read_raw_loads_as_fixture(connection: MockModbusConnection) -> None:
    raw = await AlfenCharger(connection.for_unit).async_read_raw()
    copy = MockModbusConnection()
    for unit, spaces in json.loads(json.dumps(raw)).items():
        copy.for_unit(int(unit)).load_raw(spaces)
    assert await AlfenCharger(copy.for_unit).async_read_raw() == raw


async def test_read_raw_does_not_notify(connection: MockModbusConnection) -> None:
    charger = AlfenCharger(connection.for_unit)
    await charger.async_setup()
    assert charger.scn is not None
    listener = Mock()
    for component in (
        charger.identity,
        charger.clock,
        charger.status,
        charger.scn,
        *(part for socket in charger.sockets for part in (socket.meter, socket.status)),
    ):
        component.add_update_listener(listener)
    await charger.async_read_raw()
    listener.assert_not_called()


async def test_read_raw_redacts_serial(connection: MockModbusConnection) -> None:
    charger = AlfenCharger(connection.for_unit)
    raw = await charger.async_read_raw()
    redacted = await charger.async_read_raw(redact_serial=True)
    for address in SERIAL_ADDRESSES:
        del raw["200"]["holding"][address]
    assert redacted == raw


async def test_read_raw_single_socket_no_scn(
    connection: MockModbusConnection, station: MockModbusUnit
) -> None:
    station.holding[1105] = 1
    station.fail_read(1400, IllegalDataValueError())
    raw = await AlfenCharger(connection.for_unit).async_read_raw()
    assert list(raw) == ["200", "1"]
    assert list(raw["200"]["holding"]) == STATION_ADDRESSES


async def test_read_raw_raises(
    connection: MockModbusConnection, socket_1: MockModbusUnit
) -> None:
    charger = AlfenCharger(connection.for_unit)
    await charger.async_setup()
    socket_1.fail_read(1200, IllegalDataAddressError())
    with pytest.raises(IllegalDataAddressError):
        await charger.async_read_raw()

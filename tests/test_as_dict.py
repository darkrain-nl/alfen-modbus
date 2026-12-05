from __future__ import annotations

import json
import struct

import pytest
from modbus_connection.mock import MockModbusConnection

from alfen_modbus import AlfenCharger, ChargingPhases, MeterState, MeterType

from .conftest import poll_all


def f32(value: float) -> float:
    """The float32 nearest ``value``, as the station encodes it."""
    return float(struct.unpack(">f", struct.pack(">f", value))[0])


@pytest.fixture
async def charger(connection: MockModbusConnection) -> AlfenCharger:
    charger = AlfenCharger(connection.for_unit)
    await poll_all(charger)
    return charger


async def test_identity(charger: AlfenCharger) -> None:
    assert charger.identity.as_dict() == {
        "name": "ALF_1000",
        "manufacturer": "Alfen B.V.",
        "modbus_table_version": 1,
        "firmware_version": "6.4.0-4210",
        "platform_type": "NG920",
        "serial_number": "ACE0012345",
    }


async def test_clock(charger: AlfenCharger) -> None:
    assert charger.clock.as_dict() == {
        "year": 2026,
        "month": 11,
        "day": 20,
        "hour": 14,
        "minute": 30,
        "second": 5,
        "uptime": 100.0,
        "utc_offset": 60,
    }


async def test_status(charger: AlfenCharger) -> None:
    assert charger.status.as_dict() == {
        "active_max_current": 16.0,
        "temperature": 38.5,
        "backoffice_connected": True,
        "socket_count": 2,
    }


async def test_socket_meter(charger: AlfenCharger) -> None:
    assert charger.socket_1.meter.as_dict() == {
        "state": MeterState.INITIALISED | MeterState.UPDATED,
        "reading_age": 1.5,
        "meter_type": MeterType.RTU,
        "voltage_l1_n": f32(230.1),
        "voltage_l2_n": f32(231.2),
        "voltage_l3_n": f32(229.8),
        "voltage_l1_l2": 400.0,
        "voltage_l2_l3": 401.0,
        "voltage_l3_l1": 399.0,
        "current_n": f32(0.2),
        "current_l1": 16.0,
        "current_l2": f32(15.9),
        "current_l3": f32(16.1),
        "current_sum": None,
        "power_factor_l1": f32(0.99),
        "power_factor_l2": f32(0.99),
        "power_factor_l3": f32(0.99),
        "power_factor_sum": f32(0.99),
        "frequency": f32(50.01),
        "real_power_l1": 3680.0,
        "real_power_l2": 3680.0,
        "real_power_l3": 3680.0,
        "real_power_sum": 3680.0,
        "apparent_power_l1": 3700.0,
        "apparent_power_l2": 3700.0,
        "apparent_power_l3": 3700.0,
        "apparent_power_sum": None,
        "reactive_power_l1": -12.5,
        "reactive_power_l2": -12.5,
        "reactive_power_l3": -12.5,
        "reactive_power_sum": -12.5,
        "real_energy_delivered_l1": 1234567.5,
        "real_energy_delivered_l2": 1234567.5,
        "real_energy_delivered_l3": 1234567.5,
        "real_energy_delivered_sum": 1234567.5,
        "real_energy_consumed_l1": 0.0,
        "real_energy_consumed_l2": 0.0,
        "real_energy_consumed_l3": 0.0,
        "real_energy_consumed_sum": None,
        "apparent_energy_l1": 2000000.0,
        "apparent_energy_l2": 2000000.0,
        "apparent_energy_l3": 2000000.0,
        "apparent_energy_sum": 2000000.0,
        "reactive_energy_l1": 1500.0,
        "reactive_energy_l2": 1500.0,
        "reactive_energy_l3": 1500.0,
        "reactive_energy_sum": 1500.0,
    }


async def test_socket_status(charger: AlfenCharger) -> None:
    assert charger.socket_1.status.as_dict() == {
        "operative": True,
        "mode_3_state_code": "C2",
        "actual_max_current": 16.0,
        "max_current_valid_time": 42,
        "max_current": 16.0,
        "safe_current": 6.0,
        "setpoint_accounted_for": True,
        "charging_phases": ChargingPhases.THREE,
    }


async def test_scn(charger: AlfenCharger) -> None:
    assert charger.scn is not None
    assert charger.scn.as_dict() == {
        "name": "ALF_SCN",
        "socket_count": 2,
        "consumption_l1": 10.5,
        "consumption_l2": 11.0,
        "consumption_l3": 9.5,
        "actual_max_current_l1": 25.0,
        "actual_max_current_l2": 25.0,
        "actual_max_current_l3": 25.0,
        "max_current_l1": 20.0,
        "max_current_l2": 20.0,
        "max_current_l3": 20.0,
        "valid_time_l1": 45,
        "valid_time_l2": 46,
        "valid_time_l3": 47,
        "safe_current": 6.0,
        "max_current_enabled": True,
    }


async def test_every_field_listed(charger: AlfenCharger) -> None:
    """A field added to a component must be added to its dict too."""
    assert charger.scn is not None
    for component in (
        charger.identity,
        charger.clock,
        charger.status,
        charger.socket_1.meter,
        charger.socket_1.status,
        charger.scn,
    ):
        assert list(component.as_dict()) == list(component.resolved_fields)


async def test_json_serializable(charger: AlfenCharger) -> None:
    meter = json.loads(json.dumps(charger.socket_1.meter.as_dict()))
    assert meter["state"] == 3
    assert meter["meter_type"] == 0
    assert meter["current_sum"] is None
    assert (
        json.loads(json.dumps(charger.socket_1.status.as_dict()))["charging_phases"]
        == 3
    )

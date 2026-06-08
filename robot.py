from __future__ import annotations

import asyncio
import logging

from roborock import RoborockCommand
from roborock.devices.device_manager import UserParams, create_device_manager
from roborock.exceptions import RoborockException
from roborock.web_api import RoborockApiClient

logger = logging.getLogger(__name__)

# Arm commands — sent as raw strings since the Z70 arm API is not in the
# standard RoborockCommand enum. Update these if your device uses different names.
# Run `python discover_commands.py` (see README) to list what your device supports.
ARM_ACTIONS: dict[str, str] = {
    "grab":       "rvc_req_grab_obj",
    "retract":    "rvc_stop_grab_obj",
    "pick_socks": "rvc_req_grab_obj",
    "pick_shoes": "rvc_req_grab_obj",
    "pick_towel": "rvc_req_grab_obj",
}


def clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, val))


def build_move_params(velocity: float, omega: float) -> list[dict]:
    return [{"omega": clamp(omega, -1.0, 1.0), "velocity": clamp(velocity, -1.0, 1.0), "duration": 0.15}]


class RoboRockRC:
    def __init__(self, email: str, password: str) -> None:
        self._email = email
        self._password = password
        self._manager = None
        self._device = None
        self._in_rc = False

    async def connect(self) -> str:
        """Authenticate and discover the Z70. Returns device name."""
        api = RoborockApiClient(username=self._email)
        try:
            user_data = await api.pass_login(self._password)
        except RoborockException as e:
            if "2031" not in str(e) and "two step" not in str(e).lower():
                raise
            # Two-step verification required — send code to email
            await api.request_code()
            print(f"\n>>> A verification code was sent to {self._email}")
            print(">>> Check your email, then type the code below and press Enter:\n")
            code = await asyncio.to_thread(input, "Verification code: ")
            user_data = await api.code_login(code.strip())

        params = UserParams(username=self._email, user_data=user_data)
        self._manager = await create_device_manager(params)
        devices = await self._manager.get_devices()
        if not devices:
            raise RuntimeError("No Roborock devices found on your account")

        # Prefer the Z70/Saros; fall back to the first device
        self._device = next(
            (d for d in devices if "z70" in d.name.lower() or "saros" in d.name.lower()),
            devices[0],
        )
        logger.info("Connected to %s", self._device.name)
        return self._device.name

    async def _send(self, command: RoborockCommand | str, params=None):
        if self._device is None or self._device.v1_properties is None:
            raise RuntimeError("Device not connected or does not support V1 protocol")
        return await self._device.v1_properties.command.send(command, params)

    async def rc_start(self) -> None:
        await self._send(RoborockCommand.APP_RC_START)
        self._in_rc = True
        logger.info("RC mode started")

    async def rc_move(self, velocity: float, omega: float) -> None:
        await self._send(RoborockCommand.APP_RC_MOVE, build_move_params(velocity, omega))

    async def rc_stop(self) -> None:
        await self._send(RoborockCommand.APP_RC_MOVE, build_move_params(0.0, 0.0))

    async def rc_end(self) -> None:
        if self._in_rc:
            await self._send(RoborockCommand.APP_RC_END)
            self._in_rc = False
            logger.info("RC mode ended")

    async def arm(self, action: str) -> None:
        cmd = ARM_ACTIONS.get(action)
        if cmd:
            await self._send(cmd)
            logger.info("Arm action: %s (%s)", action, cmd)

    async def dock(self) -> None:
        await self.rc_end()
        await self._send(RoborockCommand.APP_CHARGE)
        logger.info("Returning to dock")

    async def disconnect(self) -> None:
        await self.rc_end()
        if self._manager:
            await self._manager.close()
            self._manager = None

# set_sitl_params.py -- set the params needed for the CAN-ESR logger test on SITL
from pymavlink import mavutil
import time

PARAMS = {
    "SCR_ENABLE": 1,        # enable Lua scripting
    "CAN_P1_DRIVER": 1,     # enable CAN1 (binds to vcan0 in SITL)
    "CAN_P1_BITRATE": 1000000,
    "CAN_D1_PROTOCOL": 1,   # DroneCAN on CAN1
    "LOG_DISARMED": 1,      # log on the bench without arming
}


def main():
    print("Connecting to SITL on tcp:127.0.0.1:5760 ...")
    master = mavutil.mavlink_connection("tcp:127.0.0.1:5760", autoreconnect=True)
    master.wait_heartbeat(timeout=15)
    print(f"Heartbeat from system {master.target_system}")

    for name, value in PARAMS.items():
        master.mav.param_set_send(
            master.target_system,
            master.target_component,
            name.encode("utf-8"),
            float(value),
            mavutil.mavlink.MAV_PARAM_TYPE_REAL32,
        )
        time.sleep(0.25)
        print(f"  set {name} = {value}")

    print("Done. Now restart SITL so SCR_ENABLE / CAN_P1_DRIVER take effect.")


if __name__ == "__main__":
    main()

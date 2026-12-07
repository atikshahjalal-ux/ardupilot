import csv
import glob
import os
from pymavlink import mavutil

# 📍 Path targeting your active ArduPlane simulation execution folder
LOG_DIR = "./ArduPlane/logs/"

def main():
    # 1. Scan directory and isolate all available dataflash binary logs
    list_of_files = glob.glob(os.path.join(LOG_DIR, "*.BIN"))
    if not list_of_files:
        print(f"Error: No .BIN log files found in '{LOG_DIR}'")
        print("Make sure you typed 'exit' inside SITL to flush files to disk first.")
        return

    # 2. Pick the single newest .BIN file by extraction/creation timestamp
    latest_log = max(list_of_files, key=os.path.getctime)
    
    # 3. Dynamically generate a matching CSV name (e.g., prbs_00000001.csv)
    log_base_name = os.path.splitext(os.path.basename(latest_log))[0]
    csv_output = f"prbs_{log_base_name}.csv"

    print(f"Found latest binary log file : {latest_log}")
    print(f"Parsing data stream into     : {csv_output}")

    # 4. Open the binary flight log data stream
    mlog = mavutil.mavlink_connection(latest_log)

    # 5. Extract rows matching your custom data matrix format
    with open(csv_output, "w", newline="") as f:
        writer = csv.writer(f)
        
        # Exact 14-column structural layout header definition
        writer.writerow([
            "TimeUS", "SEQ", "P0", "P1", "P2", "P3", "P4", "P5", "P6", "P7",
            "FLAGS", "TEC", "REC", "STATE"
        ])

        count = 0
        while True:
            msg = mlog.recv_msg()
            if msg is None:
                break

            # Target your custom Lua metadata identity token structure
            if msg.get_type() == "PRBS":
                writer.writerow([
                    msg.TimeUS,
                    msg.SEQ,
                    msg.P0, msg.P1, msg.P2, msg.P3, msg.P4, msg.P5, msg.P6, msg.P7,
                    msg.FLAGS,
                    msg.TEC,
                    msg.REC,
                    msg.STATE
                ])
                count += 1

    print(f"Success! Processed {count} data packets into clean spreadsheet format.")

if __name__ == "__main__":
    main()

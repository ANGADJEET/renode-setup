import logging
from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import subprocess
from pathlib import Path

from renode_run import get_default_renode_path
from renode_run.utils import RenodeVariant
renode_bin = get_default_renode_path(variant=RenodeVariant.DOTNET_PORTABLE)

# Export only PYRENODE_BIN
os.environ["PYRENODE_BIN"]     = renode_bin
os.environ["PYRENODE_RUNTIME"] = "coreclr"

from pyrenode3.wrappers import Emulation, Monitor, TerminalTester
from Antmicro.Renode.Peripherals.UART import UARTBackend
from Antmicro.Renode.Analyzers import LoggingUartAnalyzer
from System import String
app = Flask(__name__)
CORS(app)

# Configure logging
logging.basicConfig(
    level=logging.DEBUG,  # Set to DEBUG for detailed trace, change to INFO or WARNING in production
    format='[%(asctime)s] %(levelname)s in %(module)s: %(message)s',
    handlers=[
        logging.StreamHandler(),  # Log to console
        # You can add FileHandler here to log to a file if needed
    ]
)

logger = logging.getLogger(__name__)


UPLOAD_DIR = "./"
os.makedirs(UPLOAD_DIR, exist_ok=True)
logger.info(f"Upload directory set to: {UPLOAD_DIR}")


def run_emulation(resc_path: Path, board_name="bt610") -> str:
    logger.info("Starting Renode emulation...")

    try:
        emu = Emulation()
        mon = Monitor()
        emu.BackendManager.SetPreferredAnalyzer(UARTBackend, LoggingUartAnalyzer)

        logger.debug(f"Executing script: {resc_path}")

        resc = Path(__file__).parent / "script.resc"
        mon.execute_script(str(resc))

        machine = emu.get_mach(board_name)
        if machine is None:
            raise RuntimeError(f"Machine '{board_name}' not found in the emulation.")
        logger.info(f"Found machine '{board_name}'")

        tester = TerminalTester(machine.sysbus.uart0, timeout=5)
        logger.info("Waiting for UART message: 'Hello World! bt610'")
        tester.WaitFor(String("Hello World! bt610"), pauseEmulation=True)
        logger.info("Received expected UART message.")

    except Exception as e:
        logger.error(f"Error during emulation: {e}", exc_info=True)
        raise
    finally:
        emu.Dispose()
        logger.info("Emulation disposed.")

    log_path = Path("hello_world-renode.log")
    output = ""
    if log_path.exists():
        logger.info(f"Reading log file: {log_path}")
        try:
            with log_path.open("r") as f:
                output = f.read()
        except Exception as e:
            logger.error(f"Failed to read log file: {e}", exc_info=True)
    else:
        logger.warning("Log file not found.")

    return output


@app.route("/upload", methods=['POST'])
def upload_scripts():
    logger.info("Received upload request.")

    # Validate ELF file presence
    if "elf_file" not in request.files:
        logger.warning("Missing ELF file in request.")
        return jsonify({"error": "Missing ELF file"}), 400

    elf = request.files["elf_file"]
    elf_filename = "hello_world.elf"
    elf_path = os.path.join(UPLOAD_DIR, elf_filename)
    try:
        elf.save(elf_path)
        logger.info(f"Saved ELF file to {elf_path}")
    except Exception as e:
        logger.error(f"Failed to save ELF file: {e}", exc_info=True)
        return jsonify({"error": "Failed to save ELF file"}), 500

    # Make ELF file executable
    try:
        subprocess.run(['chmod', '+x', elf_path], check=True)
        logger.info("ELF file made executable.")
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to make ELF file executable: {e}", exc_info=True)

    # Validate script file presence
    if "script" not in request.files:
        logger.warning("Missing script file in request.")
        return jsonify({"error": "Missing script file"}), 400

    resc = request.files["script"]
    resc_filename = "script.resc"
    resc_path = os.path.join(UPLOAD_DIR, resc_filename)
    try:
        resc.save(resc_path)
        logger.info(f"Saved script file to {resc_path}")
    except Exception as e:
        logger.error(f"Failed to save script file: {e}", exc_info=True)
        return jsonify({"error": "Failed to save script file"}), 500

    # Make script file executable (optional)
    try:
        subprocess.run(['chmod', '+x', resc_path], check=True)
        logger.info("Script file made executable.")
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to make script file executable: {e}", exc_info=True)

    # Run emulation
    try:
        results = run_emulation(Path(resc_path))
        logger.info("Emulation completed successfully.")
    except Exception as e:
        logger.error(f"Emulation failed: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500

    logger.info("Returning results to client.")
    
    return jsonify({"results": results})


if __name__ == "__main__":
    logger.info("Starting Flask app on 0.0.0.0:5000")
    app.run(host="0.0.0.0", port=5000)
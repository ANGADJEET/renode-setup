import logging
import os
import argparse
from pathlib import Path
from renode_run import get_default_renode_path
from renode_run.utils import RenodeVariant
renode_bin = get_default_renode_path(variant=RenodeVariant.DOTNET_PORTABLE)

# Export only PYRENODE_BIN
os.environ["PYRENODE_BIN"] = renode_bin
os.environ["PYRENODE_RUNTIME"] = "coreclr"

from pyrenode3.wrappers import Emulation, Monitor, TerminalTester
from Antmicro.Renode.Peripherals.UART import UARTBackend
from Antmicro.Renode.Analyzers import LoggingUartAnalyzer
from System import String


# --- Basic Configuration ---
# The shared volume directory where job data is stored
SHARED_DIR = Path("/shared")
ELF_FILENAME = "hello_world.elf"
RESC_FILENAME = "script.resc"
OUTPUT_FILENAME = "output.log" # A predictable output file

# --- Logging Setup ---
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] {%(levelname)s} %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

logger.info(f"Renode binary path set to: {renode_bin}")

def run_emulation(board_name: str, job_dir: Path) -> str:
    """
    Initializes and runs a Renode emulation.

    Args:
        board_name: The name of the machine/board to emulate.
        job_dir: The directory containing the ELF and RESC files.

    Returns:
        The captured UART output from the emulation.
    """
    logger.info(f"Setting up Renode emulation for board: '{board_name}'")
    logger.info(f"Using job directory: {job_dir}")
    emu = None
    output = ""

    try:
        emu = Emulation()
        mon = Monitor()

        # Configure UART to log to a file, making output capture reliable
        emu.BackendManager.SetPreferredAnalyzer(UARTBackend, LoggingUartAnalyzer)

        print("Trying to find the script.resc in shared job directory")
        # Look for the script in the shared job directory
        resc_path = job_dir / RESC_FILENAME
        print(f"Looking for resc file at: {resc_path}")

        if not resc_path.exists():
            raise FileNotFoundError(f"RESC script file not found: {resc_path}")

        print(f"Found resc file at: {resc_path}")
        mon.execute_script(str(resc_path))

        machine = emu.get_mach("bt610")
        if machine is None:
            raise RuntimeError(f"Machine '{board_name}' not found after running script.")
        logger.info(f"Successfully loaded machine '{board_name}'")


        tester = TerminalTester(machine.sysbus.uart0, timeout=5)
        logger.info("Waiting for UART message: 'Hello World! bt610'")
        tester.WaitFor(String("Hello World! bt610"), pauseEmulation=True)
        logger.info("Received expected UART message.")

        log_path = job_dir / "output.log"
        output = ""
        if log_path.exists():
            with log_path.open("r") as f:
                output = f.read()
        else:
            logger.warning(f"Log file not found at {log_path}. No UART output captured.")


    except Exception as e:
        logger.error(f"Error during Renode emulation: {e}", exc_info=True)
        # Re-raise the exception to signal failure to the orchestrator
        raise
    finally:
        if emu:
            emu.Dispose()
            logger.info("Renode emulation disposed.")
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run a Renode emulation inside a container.")
    parser.add_argument("--board", required=True, help="The board name to use for the emulation (e.g., 'bt610').")
    parser.add_argument("--job-path", required=True, help="The path to the job directory in the shared volume.")
    args = parser.parse_args()

    job_dir = Path(args.job_path)
    logger.info(f"Using job directory: {job_dir}")

    output_path = job_dir / OUTPUT_FILENAME
    logger.info(f"Output will be written to: {output_path}")

    try:
        # Verify required files exist before starting
        elf_file_path = job_dir / ELF_FILENAME
        resc_file_path = job_dir / RESC_FILENAME

        logger.info(f"Checking for ELF file at: {elf_file_path}")
        if not elf_file_path.exists():
            raise FileNotFoundError(f"ELF file not found: {elf_file_path}")
        logger.info(f"ELF file found at {elf_file_path}")

        logger.info(f"Checking for RESC file at: {resc_file_path}")
        if not resc_file_path.exists():
            raise FileNotFoundError(f"RESC file not found: {resc_file_path}")
        logger.info(f"RESC file found at {resc_file_path}")

        # List all files in job directory for debugging
        logger.info(f"Contents of job directory:")
        if job_dir.exists():
            for item in job_dir.iterdir():
                logger.info(f" {item.name} ({'directory' if item.is_dir() else 'file'})")
        else:
            logger.error(f"Job directory does not exist: {job_dir}")

        emulation_output = run_emulation(board_name=args.board, job_dir=job_dir)

        logger.info(f"Emulation successful. Writing output to {output_path}")
        with open(output_path, "w") as f:
            f.write("--- Emulation Output ---\n")
            f.write(emulation_output)

        # Exit with status 0 to indicate success
        exit(0)

    except Exception as e:
        error_message = f"Emulation failed: {e}"
        logger.error(error_message, exc_info=True)
        # Write the error to the output file so the user can see what went wrong
        # Make sure the parent directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w") as f:
            f.write(error_message)
        # Exit with a non-zero status code to indicate failure
        exit(1)

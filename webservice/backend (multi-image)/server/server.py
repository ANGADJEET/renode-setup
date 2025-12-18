import logging
import os
import uuid
import shutil
import docker
from flask import Flask, request, jsonify
from flask_cors import CORS

# --- Flask App Initialization ---
app = Flask(__name__)
CORS(app)

# --- Configuration ---
# Use the shared volume that's mounted by docker-compose
FLASK_TMP_DIR = '/shared/jobs'
os.makedirs(FLASK_TMP_DIR, exist_ok=True)

# --- Logging Setup ---
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(levelname)s in %(module)s: %(message)s',
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger(__name__)


def board_look_up(board_name: str) -> str:
    """
    Maps a user-friendly board name to a specific Docker image name.
    In a real application, this might query a database.
    """
    # This maps the board name from the request to the Docker image you built.
    # For now, we assume a single, versatile emulator image.
    # You could have different images for different board families, e.g.:
    # if board_name.startswith("nrf"): return "nrf-emulator:latest"
    logger.info(f"Looking up image for board: '{board_name}'")
    return "renode-emulator:latest" # The name of the image built with the Dockerfile


def run_emulation_in_docker(job_dir: str, board_name: str, image_name: str) -> dict:
    """
    Runs the emulation in a Docker container, using shared volume.
    """
    try:
        client = docker.from_env()
        logger.info(f"Starting Docker container with image '{image_name}'")

        # Log contents of job_dir before container run
        logger.info(f"Contents of job directory '{job_dir}' before mounting:")
        for file in os.listdir(job_dir):
            file_path = os.path.join(job_dir, file)
            size = os.path.getsize(file_path) if os.path.isfile(file_path) else "DIR"
            logger.info(f" {file} ({size} bytes)")

        # Ensure the required files exist
        elf_path = os.path.join(job_dir, "hello_world.elf")
        resc_path = os.path.join(job_dir, "script.resc")

        if not os.path.exists(elf_path):
            raise FileNotFoundError(f"ELF file not found: {elf_path}")
        if not os.path.exists(resc_path):
            raise FileNotFoundError(f"RESC file not found: {resc_path}")

        # Get the job ID from the job_dir path
        job_id = os.path.basename(job_dir)

        # The path in the shared volume where the Renode container will look
        shared_job_path = f"/shared/jobs/{job_id}"

        logger.info(f"Flask job_dir: {job_dir}")
        logger.info(f"Renode will access files at: {shared_job_path}")

        # The command to run inside the container
        command = ["python3", "/app/emulator.py", "--board", board_name, "--job-path", shared_job_path]

        # Use the same shared volume that Flask uses
        volumes = {
            'shared-data': {
                'bind': '/shared',
                'mode': 'rw'
            }
        }

        # Run container with shared volume
        container = client.containers.run(
            image=image_name,
            command=command,
            volumes=volumes,
            network='emulator-network',
            detach=False, # Wait for completion
            remove=True, # Clean up after completion
            stdout=True,
            stderr=True
        )

        logger.info(f"Container execution completed")

        # Get logs from the container
        container_logs = container.decode('utf-8') if hasattr(container, 'decode') else str(container)
        logger.info(f"Container logs:\n{container_logs}")

        # Read the results file produced by the emulator script
        output_path = os.path.join(job_dir, "output.log")
        if not os.path.exists(output_path):
            # List directory contents for debugging
            logger.error(f"Contents of job directory after container run:")
            for file in os.listdir(job_dir):
                logger.error(f" {file}")
            raise FileNotFoundError("Emulation finished, but the output file 'output.log' was not created.")

        with open(output_path, 'r') as f:
            emulation_output = f.read()

        return {"container_logs": container_logs, "emulation_output": emulation_output}

    except docker.errors.ImageNotFound:
        logger.error(f"Docker image '{image_name}' not found.")
        raise Exception(f"Critical error: The required Docker image '{image_name}' was not found on the host.")
    except docker.errors.APIError as e:
        logger.error(f"Docker API error: {e}", exc_info=True)
        raise Exception(f"An error occurred with the Docker daemon: {e}")
    except Exception as e:
        logger.error(f"An unexpected error occurred during emulation: {e}", exc_info=True)
        # Re-raise to be caught by the Flask endpoint handler.
        raise


@app.route("/emulate", methods=['POST'])
def handle_emulation_request():
    logger.info("Received new emulation request.")
    job_id = str(uuid.uuid4())
    current_job_dir = os.path.join(FLASK_TMP_DIR, f"job_{job_id}")
    os.makedirs(current_job_dir, exist_ok=True)
    logger.info(f"Created temporary directory for job '{job_id}': {current_job_dir}")

    try:
        # --- Validate and Save Input Files ---
        if "elf_file" not in request.files or "script_file" not in request.files:
            return jsonify({"error": "Missing 'elf_file' or 'script_file' in the form-data"}), 400

        board_name = request.form.get("board_name")
        if not board_name:
            return jsonify({"error": "Missing 'board_name' in the form-data"}), 400

        elf_file = request.files["elf_file"]
        script_file = request.files["script_file"]

        # Validate that files are not empty
        if elf_file.filename == '' or script_file.filename == '':
            return jsonify({"error": "One or more files are empty"}), 400

        # Save files with the fixed names that emulator.py expects
        elf_path = os.path.join(current_job_dir, "hello_world.elf")
        resc_path = os.path.join(current_job_dir, "script.resc")

        elf_file.save(elf_path)
        script_file.save(resc_path)

        # Verify files were saved correctly
        if not os.path.exists(elf_path) or not os.path.exists(resc_path):
            raise Exception("Failed to save uploaded files")

        elf_size = os.path.getsize(elf_path)
        resc_size = os.path.getsize(resc_path)
        logger.info(f"Saved files for board '{board_name}' to job directory:")
        logger.info(f" ELF file: {elf_path} ({elf_size} bytes)")
        logger.info(f" RESC file: {resc_path} ({resc_size} bytes)")

        # --- Run Emulation ---
        image_name = board_look_up(board_name)
        results = run_emulation_in_docker(current_job_dir, board_name, image_name)

        logger.info(f"Job '{job_id}' completed successfully.")
        return jsonify({
            "status": "success",
            "job_id": job_id,
            "results": results
        }), 200

    except Exception as e:
        logger.error(f"Error processing job '{job_id}': {e}", exc_info=True)
        return jsonify({"status": "error", "message": str(e)}), 500

    finally:
        # --- Cleanup ---
        print("You can begin cleanup")


if __name__ == "__main__":
    logger.info("Starting Flask emulation server.")
    # Run on 0.0.0.0 to be accessible from outside its own container
    app.run(host="0.0.0.0", port=5000, debug=False) # Set debug=False for productionversion: '3.8'

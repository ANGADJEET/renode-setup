# Automatic Build Instructions for STM32 CubeIDE Projects

This guide explains how to automatically build STM32 CubeIDE projects using the custom build system provided in this repository. Follow these steps for a smooth build process:

## 1. Download CubeIDE Code
- Go to [ST Developer Cloud](https://developercloud.st.com/) and generate your STM32 CubeIDE project.
- Download the ZIP file containing the generated code.

## 2. Prepare the Project Directory
- Unzip the downloaded CubeIDE project.
- Place the `templates` folder from the `examples/custom-build/` directory of this repository to your CubeIDE project.

## 3. Run the Python Script
- Open a terminal in the CubeIDE project directory.
- Run the following command to configure your project:
  ```bash
  python ./stm32-cube-cmake-vscode.py --path .
  ```

## 4. Build the CMake Project
- Configure the project for Debug preset:
  ```bash
  cmake --preset Debug
  ```
- Build the project:
  ```bash
  cmake --build --preset Debug
  ```

## 5. Output Files
- After building, you will find the following files in the `build/Debug` directory:
  - `.bin` (binary)
  - `.hex` (hexadecimal)
  - `.elf` (executable and linkable format)
  - Other build artifacts

## Reference
- For more details and advanced usage, see the original project: [stm32-cube-cmake-vscode by MaJerle](https://github.com/MaJerle/stm32-cube-cmake-vscode)

---

# How to Run Template Projects with Renode

This guide explains how to run the template projects using Renode and Jupyter Notebooks.

## 1. Set Up Your Environment
- Create a Python environment (e.g., using `venv` or `conda`).

## 2. Use the Provided Notebook
- Open `main.ipynb` for your corresponding board (e.g., STM32F476G-DISCO, STM32H753ZI).
- Update the paths for the `.elf` and `.repl` files in "writefile" block in main.ipynb to match your build output. Apart from this, one example repl and elf file is also provided in the assets for each board.

## 3. Run the Notebook
- Execute the cells in `main.ipynb` to start Renode and run your firmware.
- The output will be visible in the log file specified in `script.resc` and within the notebook.

## 4. Troubleshooting
- If you encounter permission issues when creating a local Renode environment:
  - Copy the code from `main.ipynb` and paste it into a Google Colab notebook.
  - Upload the corresponding `.elf` and `.repl` files to Colab.
  - Alternatively, use an Antmicro Colab notebook, e.g.:
    [Antmicro STM32F746G-DISCO TensorFlow Lite Micro Colab](https://colab.research.google.com/github/antmicro/test-colabs/blob/main/boards/stm32f746g_disco_tensorflow_lite_micro.ipynb#scrollTo=eaeeeec2)
  - Copy and paste your `.repl` and `.elf` files there and the main.ipynb code and run the notebook.

## 5. Output
- The output should be visible in the corresponding log file as described in `script.resc` and in the notebook output.

---
## 6. webservice
- To run the webservice we can just up the frontend using npm run dev then up flask docker server using docker run -d --name flask-server -p 5000:5000 --network emulator-network -v shared-data:/shared -v /var/run/docker.sock:/var/run/docker.sock -e DOCKER_HOST=unix:///var/run/docker.sock -e http_proxy='http://username:password@lps5.gnb.st.com:8080' -e https_proxy='http://username:password@lps5.gnb.st.com:8080' flask-server.

after this you can just add the respective files on the frontend and see the response on docker desktop or inspect element.




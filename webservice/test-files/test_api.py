import requests
import os

# Test script for the emulator API

def test_emulator_api():
    url = "http://localhost:5000/emulate"
    
    elf_file_path = "hello_world.elf" 
    resc_file_path = "script.resc"  
    
    if not os.path.exists(elf_file_path) or not os.path.exists(resc_file_path):
        print("Error: Please provide valid .elf and .resc files for testing")
        print(f"Looking for: {elf_file_path} and {resc_file_path}")
        return
    
    # Prepare the files and data for the request
    files = {
        'elf_file': open(elf_file_path, 'rb'),
        'script_file': open(resc_file_path, 'rb')
    }
    
    data = {
        'board_name': 'bt610'  # Adjust based on your board
    }
    
    try:
        print("Sending request to emulator API...")
        response = requests.post(url, files=files, data=data, timeout=180)
        
        print(f"Response status: {response.status_code}")
        print(f"Response body: {response.json()}")
        
        if response.status_code == 200:
            print("✅ Emulation completed successfully!")
        else:
            print("❌ Emulation failed!")
            
    except requests.exceptions.RequestException as e:
        print(f"Request failed: {e}")
    finally:
        # Close the files
        for file in files.values():
            file.close()

if __name__ == "__main__":
    test_emulator_api()
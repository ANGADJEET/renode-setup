import React, { useState, type ChangeEvent } from "react";

const FileUpload: React.FC = () => {
  // State for the selected files
  const [files, setFiles] = useState<File[]>([]);
  
  // State for handling UI feedback
  const [error, setError] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [logOutput, setLogOutput] = useState("");

  const handleFileChange = (event: ChangeEvent<HTMLInputElement>) => {
    if (!event.target.files) return;

    const selected = Array.from(event.target.files);
    const merged = [...files, ...selected];

    if (merged.length > 2) {
      setError("You can only select up to two files (.elf and .resc).");
      return;
    }

    // Clear previous results and errors when files change
    setError("");
    setLogOutput("");
    setFiles(merged);

    // Clear the input so picking the same file again re-triggers onChange
    event.target.value = "";
  };

  const handleUpload = () => {
    // --- 1. Validation and File Identification ---
    if (files.length !== 2) {
      setError("Please select exactly two files: one .elf and one .resc file.");
      return;
    }

    // Identify files by their extension. This is more robust.
    const elfFile = files.find((f) => f.name.endsWith(".elf"));
    const scriptFile = files.find((f) => f.name.endsWith(".resc"));

    if (!elfFile || !scriptFile) {
      setError("Both an .elf file and a .resc file must be selected.");
      return;
    }
    
    // --- 2. Set Up FormData with Correct Keys ---
    const formData = new FormData();
    formData.append("elf_file", elfFile);
    formData.append("script_file", scriptFile);
    //hardcoded board name
    formData.append("board_name","bt610")

    // --- 3. API Call with Loading and Error Handling ---
    setIsLoading(true);
    setError("");
    setLogOutput("");
    
    // The URL must match where your Flask backend is running
    const apiUrl = "http://localhost:5000/emulate";

    fetch(apiUrl, {
      method: "POST",
      body: formData,
    })
      .then((response) => {
        if (!response.ok) {
          throw new Error(`Network response was not ok: ${response.statusText}`);
        }
        return response.json();
      })
      .then((data) => {
        console.log("Upload response:", data);
        if (data.status === "success") {
          setLogOutput(data.log);
        } else {
          // Handle controlled errors from the backend
          setError(data.details || "An unknown emulation error occurred.");
          setLogOutput(data.log); // Show partial logs even on error
        }
      })
      .catch((err) => {
        console.error("Upload failed:", err);
        setError("Upload failed. Check the browser console and ensure the backend server is running.");
      })
      .finally(() => {
        setIsLoading(false);
      });
  };

  return (
    <div style={{ fontFamily: "sans-serif", maxWidth: "800px", margin: "auto" }}>
      <h2>Renode Web Emulator Frontend</h2>
      <p>Select one .elf file and one .resc script file to run an emulation.</p>
      
      <input
        type="file"
        multiple
        onChange={handleFileChange}
        // Guide the user to the correct file types
        accept=".elf,.resc"
        disabled={isLoading}
      />

      {files.length > 0 && (
        <ul>
          {files.map((f, i) => (
            <li key={i}>
              {f.name} ({f.name.endsWith('.elf') ? 'ELF' : f.name.endsWith('.resc') ? 'Script' : 'Unknown'})
              <button
                style={{ marginLeft: '10px', border: 'none', background: 'transparent', cursor: 'pointer', color: 'red' }}
                onClick={() => setFiles(files.filter((_, idx) => idx !== i))}
              >
                ✕
              </button>
            </li>
          ))}
        </ul>
      )}

      <button onClick={handleUpload} disabled={isLoading || files.length !== 2}>
        {isLoading ? "Emulating..." : "Run Emulation"}
      </button>

      {error && <p style={{ color: "red", marginTop: '15px' }}><strong>Error:</strong> {error}</p>}

      {logOutput && (
        <div style={{ marginTop: '20px' }}>
          <h3>Emulation Log:</h3>
          <pre
            style={{
              background: "#f4f4f4",
              border: "1px solid #ddd",
              padding: "10px",
              whiteSpace: "pre-wrap", // Wrap long lines
              wordWrap: "break-word",
              maxHeight: "400px",
              overflowY: "auto",
            }}
          >
            {logOutput}
          </pre>
        </div>
      )}
    </div>
  );
};

export default FileUpload;
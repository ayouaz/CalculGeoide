const form = document.getElementById("workflow-form");
const statusBox = document.getElementById("status");
const resultsBox = document.getElementById("results");

form.addEventListener("submit", async (event) => {
    event.preventDefault();
    statusBox.textContent = "Execution en cours...";
    resultsBox.textContent = "";

    const formData = new FormData(form);
    const runMode = formData.get("run_mode");
    const gcpsFile = formData.get("gcps_file");
    const trajectoryFile = formData.get("trajectory_file");

    try {
        let response;
        if (runMode === "upload") {
            if (!(gcpsFile instanceof File) || gcpsFile.size === 0) {
                throw new Error("Le fichier GCP est requis en mode upload.");
            }
            if (!(trajectoryFile instanceof File) || trajectoryFile.size === 0) {
                throw new Error("Le fichier trajectoire est requis en mode upload.");
            }
            formData.delete("run_mode");
            response = await fetch("/api/v1/workflows/from-files", {
                method: "POST",
                body: formData
            });
        } else {
            const payload = Object.fromEntries(formData.entries());
            payload.grid_step_m = Number(payload.grid_step_m);
            payload.bbox_margin_m = Number(payload.bbox_margin_m);
            payload.show_plot = false;
            delete payload.run_mode;
            delete payload.gcps_file;
            delete payload.trajectory_file;
            response = await fetch("/api/v1/workflows/mock", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify(payload)
            });
        }
        const data = await response.json();
        if (!response.ok) {
            throw new Error(typeof data.detail === "string" ? data.detail : JSON.stringify(data, null, 2));
        }
        statusBox.textContent = "Workflow termine avec succes.";
        resultsBox.textContent = JSON.stringify(data, null, 2);
    } catch (error) {
        statusBox.textContent = "Execution en erreur.";
        resultsBox.textContent = error.message;
    }
});

const form = document.getElementById("workflow-form");
const statusBox = document.getElementById("status");
const resultsBox = document.getElementById("results");

form.addEventListener("submit", async (event) => {
    event.preventDefault();
    statusBox.textContent = "Execution en cours...";
    resultsBox.textContent = "";

    const formData = new FormData(form);
    const payload = Object.fromEntries(formData.entries());
    payload.grid_step_m = Number(payload.grid_step_m);
    payload.bbox_margin_m = Number(payload.bbox_margin_m);
    payload.show_plot = false;

    try {
        const response = await fetch("/api/v1/workflows/mock", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(payload)
        });
        const data = await response.json();
        if (!response.ok) {
            throw new Error(JSON.stringify(data, null, 2));
        }
        statusBox.textContent = "Workflow termine avec succes.";
        resultsBox.textContent = JSON.stringify(data, null, 2);
    } catch (error) {
        statusBox.textContent = "Execution en erreur.";
        resultsBox.textContent = error.message;
    }
});

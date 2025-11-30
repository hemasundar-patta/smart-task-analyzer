const tasks = [];

const taskForm = document.getElementById("taskForm");
const taskInput = document.getElementById("taskInput");
const analyzeBtn = document.getElementById("analyzeBtn");
const strategySelect = document.getElementById("strategy");
const resultsDiv = document.getElementById("results");
const warningsDiv = document.getElementById("warnings");

taskForm.addEventListener("submit", (e) => {
  e.preventDefault();
  const title = document.getElementById("title").value.trim();
  const due_date = document.getElementById("due_date").value;
  const estimated_hours = Number(document.getElementById("estimated_hours").value || 1);
  const importance = Number(document.getElementById("importance").value || 5);
  const external_id = document.getElementById("external_id").value.trim();
  const depsRaw = document.getElementById("dependencies").value.trim();

  if (!title || !due_date || !external_id) {
    alert("Title, due date and external ID are required.");
    return;
  }

  const dependencies = depsRaw
    ? depsRaw.split(",").map((d) => d.trim()).filter(Boolean)
    : [];

  tasks.push({
    title,
    due_date,
    estimated_hours,
    importance,
    external_id,
    dependencies,
  });

  taskInput.value = JSON.stringify(tasks, null, 2);
  taskForm.reset();
});

analyzeBtn.addEventListener("click", async () => {
  let parsed;
  try {
    parsed = JSON.parse(taskInput.value || "[]");
    if (!Array.isArray(parsed)) {
      throw new Error("JSON must be an array of tasks.");
    }
  } catch (err) {
    alert("Invalid JSON format: " + err.message);
    return;
  }

  const strategy = strategySelect.value;

  try {
    resultsDiv.innerHTML = "<p>Analyzing...</p>";
    warningsDiv.innerHTML = "";

    const response = await fetch(`/api/tasks/analyze/?strategy=${strategy}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(parsed),
    });

    if (!response.ok) {
      const errorData = await response.json();
      throw new Error(errorData.error || "Server error");
    }

    const data = await response.json();
    displayResults(data);
  } catch (err) {
    resultsDiv.innerHTML = "";
    alert("Failed to analyze tasks: " + err.message);
  }
});

function displayResults(data) {
  const { tasks = [], warnings = [] } = data;
  resultsDiv.innerHTML = "";

  if (warnings.length > 0) {
    warningsDiv.innerHTML = warnings.map((w) => `<p class="warning">${w}</p>`).join("");
  }

  if (tasks.length === 0) {
    resultsDiv.innerHTML = "<p>No tasks to display.</p>";
    return;
  }

  tasks.forEach((task) => {
    const card = document.createElement("div");
    card.className = "task-card";

    let priorityClass = "priority-low";
    if (task.score >= 300) priorityClass = "priority-high";
    else if (task.score >= 200) priorityClass = "priority-medium";

    card.innerHTML = `
      <div class="task-header ${priorityClass}">
        <h3>${task.title}</h3>
        <span class="score">Score: ${task.score}</span>
      </div>
      <div class="task-body">
        <p><strong>Due:</strong> ${task.due_date || "N/A"}</p>
        <p><strong>Estimated Hours:</strong> ${task.estimated_hours}</p>
        <p><strong>Importance:</strong> ${task.importance}</p>
        <p><strong>Dependencies:</strong> ${
          (task.dependencies || []).join(", ") || "None"
        }</p>
        <p class="explanation">${task.explanation}</p>
      </div>
    `;
    resultsDiv.appendChild(card);
  });
}

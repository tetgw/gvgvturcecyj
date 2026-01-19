const buttons = document.querySelectorAll(".pill");
const scanWindow = document.getElementById("scanWindow");
const expressionLabel = document.getElementById("expressionLabel");
const expressionFooter = document.getElementById("expressionFooter");

const labels = {
  awake: "Olhos Abertos",
  blink: "Olhos Fechados",
  smile: "Sorriso",
  focus: "Foco",
};

const states = {
  awake: "expression-awake",
  blink: "expression-blink",
  smile: "expression-smile",
  focus: "expression-focus",
};

function setExpression(state) {
  scanWindow.classList.remove(...Object.values(states));
  scanWindow.classList.add(states[state]);
  expressionLabel.textContent = labels[state];
  expressionFooter.textContent = labels[state];
  buttons.forEach((button) => {
    button.classList.toggle("active", button.dataset.expression === state);
  });
}

buttons.forEach((button) => {
  button.addEventListener("click", () => {
    const state = button.dataset.expression;
    setExpression(state);
  });
});

setExpression("awake");

// ==========================================
// BUDDIES - SIGNUP STEP 3
// COMPANION SELECTION
// ==========================================

const companionCards = document.querySelectorAll(".companion-card");

const continueBtn = document.getElementById("continueBtn");
const backBtn = document.getElementById("backBtn");

// ==========================================
// CHECK REQUIRED ELEMENTS
// ==========================================

if (!companionCards.length || !continueBtn || !backBtn) {
  throw new Error("Companion selection elements are missing.");
}

// ==========================================
// CHECK PREVIOUS INFORMATION
// ==========================================

const email = sessionStorage.getItem("email");
const firstName = sessionStorage.getItem("firstName");

if (!email || !firstName) {
  alert("Please complete your personal information first.");

  window.location.href = "../SIGNUP/index.html";
}

// ==========================================
// PLAN
// ==========================================

const userPlan = "free";

let selectedCompanions = [];

try {
  selectedCompanions = JSON.parse(
    sessionStorage.getItem("selectedCompanions") || "[]",
  );

  if (!Array.isArray(selectedCompanions)) {
    selectedCompanions = [];
  }
} catch {
  selectedCompanions = [];
}

// ==========================================
// RESTORE PREVIOUS SELECTION
// ==========================================

function updateSelection() {
  companionCards.forEach((card) => {
    const companion = card.dataset.companion;

    card.classList.toggle("selected", selectedCompanions.includes(companion));
  });

  continueBtn.disabled = selectedCompanions.length === 0;
}

updateSelection();

// ==========================================
// SELECT COMPANION
// ==========================================

companionCards.forEach((card) => {
  card.addEventListener("click", () => {
    const companion = card.dataset.companion;

    if (userPlan === "free") {
      selectedCompanions = [companion];
    } else {
      if (selectedCompanions.includes(companion)) {
        selectedCompanions = selectedCompanions.filter(
          (item) => item !== companion,
        );
      } else {
        selectedCompanions.push(companion);
      }
    }

    sessionStorage.setItem(
      "selectedCompanions",
      JSON.stringify(selectedCompanions),
    );

    updateSelection();
  });
});

// ==========================================
// BACK BUTTON
// ==========================================

backBtn.addEventListener("click", () => {
  window.location.href = "../SIGNUP 2/index.html";
});

// ==========================================
// CONTINUE
// ==========================================

continueBtn.addEventListener("click", () => {
  if (selectedCompanions.length === 0) {
    alert("Please select a companion.");
    return;
  }

  sessionStorage.setItem(
    "selectedCompanions",
    JSON.stringify(selectedCompanions),
  );

  continueBtn.disabled = true;
  continueBtn.textContent = "Continuing...";

  window.location.href = "../SIGN UP 4/index.html";
});

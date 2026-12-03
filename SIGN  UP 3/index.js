const companionCards = document.querySelectorAll(".companion-card");

const continueBtn = document.getElementById("continueBtn");

const backBtn = document.getElementById("backBtn");

// Change this when connecting subscription plans
const userPlan = "free";

let selectedCompanions = [];

// Companion selection
companionCards.forEach((card) => {
  card.addEventListener("click", () => {
    const companion = card.dataset.companion;

    if (userPlan === "free") {
      // Free users can select only one
      companionCards.forEach((item) => {
        item.classList.remove("selected");
      });

      selectedCompanions = [companion];

      card.classList.add("selected");
    } else {
      // Premium users can select multiple
      card.classList.toggle("selected");

      if (selectedCompanions.includes(companion)) {
        selectedCompanions = selectedCompanions.filter(
          (item) => item !== companion,
        );
      } else {
        selectedCompanions.push(companion);
      }
    }

    // Enable continue button
    continueBtn.disabled = selectedCompanions.length === 0;
  });
});

// Continue
continueBtn.addEventListener("click", () => {
  if (selectedCompanions.length === 0) {
    return;
  }

  sessionStorage.setItem(
    "selectedCompanions",
    JSON.stringify(selectedCompanions),
  );

  window.location.href = "../SIGN UP 4/index.html";
});

// Back
backBtn.addEventListener("click", () => {
  window.location.href = "../SIGNUP 2/index.html";
});

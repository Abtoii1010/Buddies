const genderCards = document.querySelectorAll(".gender-card");
const continueBtn = document.getElementById("continueBtn");

let selectedGender = null;

genderCards.forEach((card) => {
  card.addEventListener("click", () => {
    genderCards.forEach((item) => {
      item.classList.remove("selected");
    });

    card.classList.add("selected");

    selectedGender = card.dataset.gender;

    continueBtn.disabled = false;
  });
});

continueBtn.addEventListener("click", () => {
  if (!selectedGender) return;

  sessionStorage.setItem("gender", selectedGender);

  window.location.href = "../SIGNUP 2/index.html";
});

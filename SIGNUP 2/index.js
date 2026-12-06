// ==========================================
// BUDDIES - SIGNUP STEP 2
// PERSONAL INFORMATION
// ==========================================

const personalForm = document.getElementById("personalForm");

const firstNameInput = document.getElementById("firstname");
const lastNameInput = document.getElementById("lastname");
const dobInput = document.getElementById("dob");
const genderInput = document.getElementById("gender");

const backBtn = document.getElementById("backBtn");
const continueBtn = document.getElementById("continueBtn");

// ==========================================
// CHECK ELEMENTS
// ==========================================

if (
  !personalForm ||
  !firstNameInput ||
  !lastNameInput ||
  !dobInput ||
  !genderInput ||
  !backBtn ||
  !continueBtn
) {
  throw new Error("Signup 2: Required HTML elements are missing.");
}

// ==========================================
// CHECK PREVIOUS SIGNUP STEP
// ==========================================

const email = sessionStorage.getItem("email");

if (!email) {
  alert("Please start by entering your account details.");

  window.location.href = "../SIGNUP/index.html";
}

// ==========================================
// MAXIMUM DATE
// ==========================================

const today = new Date();

const localToday = [
  today.getFullYear(),
  String(today.getMonth() + 1).padStart(2, "0"),
  String(today.getDate()).padStart(2, "0"),
].join("-");

dobInput.max = localToday;

// ==========================================
// RESTORE PREVIOUSLY ENTERED INFORMATION
// ==========================================

firstNameInput.value = sessionStorage.getItem("firstName") || "";
lastNameInput.value = sessionStorage.getItem("lastName") || "";
dobInput.value = sessionStorage.getItem("dateOfBirth") || "";
genderInput.value = sessionStorage.getItem("gender") || "";

// ==========================================
// BACK BUTTON
// ==========================================

backBtn.addEventListener("click", () => {
  window.location.href = "../SIGNUP/index.html";
});

// ==========================================
// SAVE INFORMATION
// ==========================================

personalForm.addEventListener("submit", (event) => {
  event.preventDefault();

  const first = firstNameInput.value.trim();
  const last = lastNameInput.value.trim();
  const birth = dobInput.value;
  const selectedGender = genderInput.value;

  if (!first || !last || !birth || !selectedGender) {
    alert("Please complete all fields.");
    return;
  }

  if (first.length < 2 || last.length < 2) {
    alert("Names must contain at least 2 characters.");
    return;
  }

  if (birth > localToday) {
    alert("Date of birth cannot be in the future.");
    return;
  }

  // SAVE INFORMATION

  sessionStorage.setItem("firstName", first);
  sessionStorage.setItem("lastName", last);
  sessionStorage.setItem("dateOfBirth", birth);
  sessionStorage.setItem("gender", selectedGender);

  // CONTINUE

  continueBtn.disabled = true;
  continueBtn.textContent = "Saving...";

  window.location.href = "../SIGN  UP 3/index.html";
});

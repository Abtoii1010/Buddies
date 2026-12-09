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
// NAVIGATION
// ==========================================

const FORM_URL = new URL("../form/index.html", location.href).href;

const GENDER_URL = new URL("../SHOW%20SIGNUP/index.html", location.href).href;

const NEXT_URL = new URL("../SIGN%20%20UP%203/index.html", location.href).href;

// ==========================================
// CHECK HTML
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
  throw new Error("Signup 2: Required elements are missing.");
}

// ==========================================
// VERIFY ACCOUNT
// ==========================================

const email = sessionStorage.getItem("email");

if (!email) {
  alert("Your account details could not be found. Please register again.");

  location.replace(FORM_URL);
  throw new Error("Missing account email.");
}

// ==========================================
// DATE VALIDATION
// ==========================================

const today = new Date();

const localToday = [
  today.getFullYear(),
  String(today.getMonth() + 1).padStart(2, "0"),
  String(today.getDate()).padStart(2, "0"),
].join("-");

dobInput.max = localToday;

// ==========================================
// RESTORE SAVED INFORMATION
// ==========================================

const signupName = (sessionStorage.getItem("signupName") || "").trim();

firstNameInput.value =
  sessionStorage.getItem("firstName") || signupName.split(/\s+/)[0] || "";

lastNameInput.value = sessionStorage.getItem("lastName") || "";

dobInput.value = sessionStorage.getItem("dateOfBirth") || "";

genderInput.value = sessionStorage.getItem("gender") || "";

// ==========================================
// BACK BUTTON
// ==========================================

backBtn.addEventListener("click", () => {
  location.href = GENDER_URL;
});

// ==========================================
// SAVE INFORMATION
// ==========================================

personalForm.addEventListener("submit", (event) => {
  event.preventDefault();

  const first = firstNameInput.value.trim();
  const last = lastNameInput.value.trim();
  const birth = dobInput.value;

  const selectedGender =
    genderInput.value || sessionStorage.getItem("gender") || "";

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

  // SAVE ALL INFORMATION

  sessionStorage.setItem("email", email);
  sessionStorage.setItem("firstName", first);
  sessionStorage.setItem("lastName", last);
  sessionStorage.setItem("dateOfBirth", birth);
  sessionStorage.setItem("gender", selectedGender);

  // PREVENT DOUBLE SUBMISSION

  continueBtn.disabled = true;
  continueBtn.textContent = "Saving...";

  location.href = NEXT_URL;
});
